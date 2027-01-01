#!/usr/bin/env python3
"""Funnel de validation automatique F55.

  A plateau   periodes de selection : le candidat survit a cout x2 et ses voisins gagnent aussi
  B filtre    2018 + 2021-2022 (hors fitness) : R > 0 et t >= B_T
  C preuve    2012-2017 (hors fitness, jamais vu) : R > 0 et p <= seuil LOND, qui durcit a chaque test
  Symbole absent de results/history_start.json (pas d'historique avant 2018) : B = 2018, C = 2021-2022.
  D book      correlation journaliere < 0.5 avec chaque strategie deja retenue, sur les deux pods
  Dans ce cas, pour les candidats du holdout du 30/12 (2021-2022 deja vu), B et C sont inverses.
  -> DEMO     prouvee. VEILLE : ratee de peu en C (R > 0, t >= 1), a suivre en demo sans argent. Aucun ordre n'est passe ici.
  Ensuite prop.py construit le book sous contraintes prop.

Usage :
  python scripts/funnel.py step POD SYM     une passe (appelee par la boucle ENTRE deux manches, donc sans conflit de .done)
  python scripts/funnel.py seed POD         fait entrer results/holdout_candidates.json (fait tout seul a la 1re passe)
  python scripts/funnel.py report
  python scripts/funnel.py selftest         simulation locale, sans pod
Acces : POD_HOST, POD_KEY, PORT_72, PORT_P2. Etat : results/funnel_state_<POD>.json
"""
import json, math, os, random, subprocess, sys, time
from statistics import NormalDist, median
from evolve_gen_72 import SPACE55, canon, canon_tag, parse_tag, tag_of

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
# i1504 de p2 n'a pas toutes les donnees : i1503 sur les deux pods. Autre valeur : FUNNEL_INST_P2="i1503 .wpi33 97"
INST = {p: tuple(os.environ.get("FUNNEL_INST_" + p.upper(), "i1503 .wpi33 96").split()) for p in ("72", "p2")}   # display 96 : la factory tient :97 (i1502) -> conflit X -> terminal mort en 8-10s
SEL = [("2019.01.01", "2021.01.01"), ("2023.01.01", "2025.01.01"), ("2025.01.01", "2026.09.30")]
Y2018 = [("2018.03.01", "2019.01.01")]     # donnees a partir de 2018 : 2 mois laisses aux EMA200 H4
Y2122 = [("2021.01.01", "2023.01.01")]
NEW_PER_STEP = 10       # nouveaux candidats par symbole et par passe
NEIGH_POS = 0.70        # part minimale de voisins positifs
NEIGH_KEEP = 0.50       # R/trade median des voisins >= 50 % de celui du candidat
B_T = 0.5
WATCH_T = 1.0
ALPHA = 0.05            # par pod, soit 10 % au total
MAX_CORR = 0.5
MAX_FAIL = 3            # pannes de suite avant mise de cote
CONTROL = "F55_L6_l3_T25_t50_R0_V0_S4_D2_A14_O0.25_X28_P2.50_Q5.00_TR2631_H48"
OPEN = ("A", "B", "C", "D")


class TerminalDown(RuntimeError):
    """Le terminal MT5 n'a joue aucune passe (collector absent ou 0).
    Distinct d'un 'aucun trade' reel (collector>0 mais parse vide)."""


class PodRunner:
    def __init__(self, pod):
        try: self.host, self.key, self.port = "root@" + os.environ["POD_HOST"], os.path.expanduser(os.environ["POD_KEY"]), os.environ["PORT_" + pod.upper()]
        except KeyError as e: sys.exit("variable d'environnement manquante : %s" % e)
        self.pod, self.sent = pod, False
        self.lab = os.environ.get("IMPLAB", "C:/EAFarm/MT5/IMPLAB")

    def sh(self, c, t=3600):
        last = None
        for i in range(4):
            r = subprocess.run(["ssh", "-i", self.key, "-p", self.port, "-o", "StrictHostKeyChecking=no", self.host, c], capture_output=True, text=True, timeout=t)
            if r.returncode == 0: return r.stdout
            last = r.stderr[-300:]
            time.sleep(5 + 10 * i)
        raise RuntimeError("ssh : " + (last or ""))

    def scp(self, a, b):
        last = None                                  # scp: Connection closed (transitoire, pods charges) -> retry 4x
        for i in range(4):
            r = subprocess.run(["scp", "-q", "-i", self.key, "-P", self.port, "-o", "StrictHostKeyChecking=no", a, self.host + ":" + b], capture_output=True, text=True, timeout=300)
            if r.returncode == 0: return
            last = (r.stderr or "")[-200:]
            time.sleep(3 + 6 * i)
        raise RuntimeError("scp : " + (last or ""))

    def pod_py(self, *a):
        if not self.sent: self.scp(os.path.join(HERE, "funnel_pod.py"), "/root/mt5/funnel_pod.py"); self.sent = True
        return json.loads(self.sh("cd /root/mt5 && python3 funnel_pod.py " + " ".join(a)).strip().splitlines()[-1])

    def intake(self, sym): return self.pod_py("intake", sym)

    def collected(self, inst):
        """Dernier compteur du collector 'collected <inst> N res <tdir>' -> N, ou None si absent.
        Distingue 'terminal en panne (0 res)' d'un 'aucun trade' (N>0 mais parse vide)."""
        out = self.sh("grep '^collected %s ' /root/opt_pod.log | tail -1" % inst).strip()
        try:
            return int(out.split()[2])   # 'collected <inst> <N> res <tdir>' : N est au champ [2]
        except (IndexError, ValueError):
            return None

    def run(self, sym, tags, periods, tdir="funnel"):
        if os.environ.get("FUNNEL_PARALLEL") != "1":   # en parallele (i1503 separe) : ne pas attendre la factory
            for _ in range(20):         # laisse finir les restes de la manche (5 min max)
                _o = self.sh("pgrep -f '[s]tagger_run|[o]pt_pod2' || true")
                _busy = [l for l in _o.splitlines() if ("stagger_run" in l or "opt_pod2" in l) and "pgrep" not in l]
                if not _busy: break
                time.sleep(15)
            else: raise RuntimeError("manche en cours sur le pod")
        exp = self.lab + "/MQL5/Experts/eepeek/"
        tpl = open(exp + "AXIS_V5_OPT_TEMPLATE.mq5", encoding="utf-8", errors="ignore").read()
        i = tpl.index("string GENES[]={"); j = tpl.index("};", i)
        mq5 = exp + "AXIS_V5_FUNNEL_%s.mq5" % self.pod; ex5 = mq5[:-4] + ".ex5"
        open(mq5, "w", encoding="utf-8").write(tpl[:i] + "string GENES[]={" + ",".join('"%s"' % t for t in tags) + "}" + tpl[j+1:])
        if os.path.exists(ex5): os.remove(ex5)
        for att in range(3):                      # compile transitoirement en echec (MetaEditor partage par 2 run concurrents) : on reessaie
            subprocess.run(["cmd", "/c", (self.lab + "/MetaEditor64.exe").replace("/", "\\") + " /compile:" + mq5.replace("/", "\\") + " /log"], capture_output=True, timeout=180)
            if os.path.exists(ex5): break
            print("   compile %s vide (att %d/3) — retry" % (self.pod, att + 1), flush=True)
            time.sleep(5 + 10 * att)
        if not os.path.exists(ex5): raise RuntimeError("compilation echouee")
        inst, wpi, disp = INST[self.pod]
        self.scp(ex5, "/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % inst)
        out = {}
        for k, (d1, d2) in enumerate(periods):      # un dossier par periode : une periode vide est visible
            r = {}
            n = None
            down = False
            long_panne = 0                         # essais 'longs' a collector==0 : vraie panne, pas un blip 3 s
            for att in range(3):                    # le terminal sort parfois en 3 s (charge du pod) : on reessaie
                self.sh("rm -rf /root/mt5/traces_%s && mkdir -p /root/mt5/traces_%s" % (tdir, tdir))
                _t = time.time()
                self.sh("TDIR=%s bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1" % (tdir, sym, d1, d2, len(tags) - 1, inst, wpi, disp))
                _dur = time.time() - _t
                r = self.pod_py("parse", "traces_" + tdir)
                if any(bool(x) for x in r.values()):
                    down = False
                    break
                n = self.collected(inst)
                if n is not None and n > 0:        # passes jouees mais aucun trade : resultat reel, retry inutile
                    print("   [%s %s] aucun trade (collector=%d) — retry inutile" % (tdir, sym, n), flush=True)
                    down = False
                    break
                if n is None and att == 0:         # aucune ligne 'collected' des le 1er essai :
                    # le collector n'a pas tourne (terminal mort, pas un blip 3 s) -> reessayer est inutile
                    print("   [%s %s] terminal mort (collector absent des le 1er essai) — abandon" % (tdir, sym), flush=True)
                    down = True
                    break
                if _dur > 90:                      # run complet (>= 90 s) mais 0 passe : vraie panne dispatcher/wine
                    long_panne += 1
                down = True                        # collector 0 : aucune passe jouee -> terminal en panne
                print("   [%s %s] parse vide (att %d/3) : collector=%s (%s, %.0fs)" % (tdir, sym, att + 1, n,
                      "terminal en panne" if n == 0 else "aucun signal", _dur), flush=True)
                if long_panne >= 2:                # 2 vraies pannes longues consecutives : la 3e ne reussira pas
                    print("   [%s %s] terminal en panne confirmee (2 runs longs a 0 passe) — abandon" % (tdir, sym), flush=True)
                    break
                time.sleep(15 + 15 * att)          # backoff croissant : laisse le dispatcher wine/IPC se relancer
            out[k] = r
            if down:
                # Ne pas confondre panne infra (0 passe) avec 'aucun trade' reel :
                # lever permet a step()/go() d'incrementer fail et de requalifier en PANNE,
                # au lieu de laisser le symbole bloque dans A/B sur un terminal mort.
                raise TerminalDown("%s : terminal en panne (collector=%s, 0 passe jouee) sur %s" % (sym, n, d1))
        return out


# ---------- outils ----------
def merge(per, tag):
    """cumule les periodes ; None si aucun trade."""
    l = [d[tag] for d in per.values() if d.get(tag)]
    if not l: return None
    day = {}
    for x in l: day.update(x["day"])
    v = list(day.values()); k = len(v); mu = sum(v) / k
    sd = math.sqrt(sum((x - mu) ** 2 for x in v) / (k - 1)) if k > 1 else 0
    return dict(R=round(sum(x["R"] for x in l), 2), R2=round(sum(x["R2"] for x in l), 2), n=sum(x["n"] for x in l),
                tr=sorted(q for x in l for q in x.get("tr", [])), dd=max(x["dd"] for x in l), t=round(mu / sd * math.sqrt(k), 3) if sd > 0 else 0.0, day=day)

def triplet(tag):
    g = canon(parse_tag(tag)); return "%d-%d-%d" % (g["look"], g["look2"], g["rev"])

def neighbours(tag):
    """un seul gene change a la fois, d'un cran ; sans trailing en plus."""
    g = canon(parse_tag(tag)); out = []
    for k in ("sl", "tp"):
        vals = sorted(set(SPACE55[k])); i = min(range(len(vals)), key=lambda q: abs(vals[q] - g[k]))
        out += [dict(g, **{k: vals[q]}) for q in (i - 1, i + 1) if 0 <= q < len(vals)]
    out += [dict(g, trail=0)]
    me = tag_of(g)
    return sorted({tag_of(canon(x)) for x in out} - {me})

def lond_alpha(i, wins):
    """LOND : FDR controle sur un flux sans fin de tests ; gamma_i proportionnel a i^-1.6."""
    return ALPHA * i ** -1.6 / 2.2858 * (wins + 1)

def corr(a, b):
    ds = sorted(set(a) | set(b))
    if len(ds) < 30: return 1.0
    x = [a.get(d, 0.0) for d in ds]; y = [b.get(d, 0.0) for d in ds]; mx, my = sum(x) / len(x), sum(y) / len(y)
    vx, vy = sum((q - mx) ** 2 for q in x), sum((q - my) ** 2 for q in y)
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / math.sqrt(vx * vy) if vx > 0 and vy > 0 else 1.0

def path(pod): return os.path.join(RES, "funnel_state_%s.json" % pod)

def load(pod):
    if os.path.exists(path(pod)): return json.load(open(path(pod)))
    return dict(cands={}, ledger=[])

def save(pod, st):
    tmp = path(pod) + ".tmp"
    with open(tmp, "w") as f: json.dump(st, f, indent=1)
    os.replace(tmp, path(pod))

def history():
    """{symbole: premiere annee importee et verifiee}, recopie de check_old_data.py apres import et test sur le pod."""
    p = os.path.join(RES, "history_start.json")
    return json.load(open(p)) if os.path.exists(p) else {}

def periods_of(c, s, hist=None):
    y = (history() if hist is None else hist).get(c["sym"])
    if y:
        old = [("%d.03.01" % y, "2015.01.01"), ("2015.01.01", "2018.01.01")] if y < 2015 else [("%d.03.01" % y, "2018.01.01")]
        return Y2018 + Y2122 if s == "B" else old
    return Y2018 if (s == "B") != bool(c.get("seen")) else Y2122

def add(st, sym, tag, fit=None, seen=False, other=None):
    tag = canon_tag(tag); key = sym + "|" + tag; tri = triplet(tag)
    if key in st["cands"]: return False
    # un triplet juge en B ou C ne revient pas avec d'autres reglages : ce serait repecher sur le holdout
    if any(c["sym"] == sym and c["tri"] == tri and ("B" in c["res"] or c["stage"] in OPEN) for c in list(st["cands"].values()) + list((other or {}).get("cands", {}).values())): return False
    st["cands"][key] = dict(sym=sym, tag=tag, tri=tri, fit=fit, stage="A", seen=seen, res={}, why="", fail=0, since=time.strftime("%Y-%m-%d %H:%M"))
    return True


# ---------- une passe ----------
def step(pod, sym, runner, st, store=save, other=None, hist=None):
    hist = history() if hist is None else hist
    mine = lambda s: [c for c in st["cands"].values() if c["sym"] == sym and c["stage"] == s]
    if len(mine("A")) < NEW_PER_STEP:
        k = NEW_PER_STEP - len(mine("A"))
        for tag, fit, n in runner.intake(sym):
            if k <= 0: break
            k -= add(st, sym, tag, fit, other=other)
        store(pod, st)

    def go(cs, tags, periods):
        """None = panne (aucune trace sur une periode) : on reessaie a la passe suivante."""
        tags = list(dict.fromkeys(tags + [CONTROL]))
        if len(tags) < 2: tags.append(neighbours(CONTROL)[0])       # plage 0..0 = pas une optimisation MT5
        try:
            per = runner.run(sym, tags, periods)
            empty = [periods[k] for k, d in per.items() if not any(d.values())]
            err = "aucun trade sur %s" % empty if empty else None
        except Exception as e: err = str(e)[-200:]
        if not err: return per
        print("PANNE %s : %s" % (sym, err), flush=True)
        # panne d'infra (terminal mort / 0 passe jouee = collector 0) et 'manche en cours'
        # ne consomment pas `fail` : ce sont des pannes retryables, pas un verdict candidat.
        # Sinon une coupure du terminal i1503 parkerait tout le book en PANNE (cf panne_fra.md).
        if "manche en cours" not in err and "aucun trade" not in err and "terminal en panne" not in err:
            for c in cs:
                c["fail"] += 1; c["why"] = err
                if c["fail"] >= MAX_FAIL: c["why"] = "PANNE " + c["stage"] + " : " + err; c["stage"] = "PANNE"
        store(pod, st); return None

    def verdict(c, s, ok, why, nxt):
        c["fail"] = 0; c["why"] = why; c["stage"] = nxt if ok else "REJET_" + s
        print("%s %-14s %s %s | %s" % (s, sym, "OK   " if ok else "REJET", c["tag"], why), flush=True)

    slim = lambda r: {k: v for k, v in r.items() if k not in ("day", "tr")} if r else None

    cs = mine("A")
    if cs:
        nb = {c["tag"]: neighbours(c["tag"]) for c in cs}
        per = go(cs, [t for c in cs for t in [c["tag"]] + nb[c["tag"]]], SEL)
        if per:
            for c in cs:
                r = merge(per, c["tag"]); c["res"]["A"] = slim(r)
                if not r: verdict(c, "A", False, "aucun trade", ""); continue
                m = [x for x in (merge(per, t) for t in nb[c["tag"]])]
                pos = sum(1 for x in m if x and x["R"] > 0) / len(m); med = median(x["R"] / x["n"] if x else 0.0 for x in m)
                ok = r["R"] > 0 and r["R2"] > -0.30 * r["R"] and pos >= NEIGH_POS and med >= NEIGH_KEEP * r["R"] / r["n"]
                verdict(c, "A", ok, "R=%.1f coutx2=%.1f voisins+ %.0f%% medR=%.3f/%.3f" % (r["R"], r["R2"], 100 * pos, med, r["R"] / r["n"]), "B")
            store(pod, st)
    void = dict(R=0.0, R2=0.0, n=0, dd=0, t=0.0, day={}, tr=[])
    for seen in (False, True):
        cs = [c for c in mine("B") if bool(c.get("seen")) == seen]
        per = go(cs, [c["tag"] for c in cs], periods_of(cs[0], "B", hist)) if cs else None
        if per:
            for c in cs:
                r = merge(per, c["tag"]) or void; c["res"]["B"] = slim(r); c["day"] = dict(r["day"]); c["tr"] = r["tr"]
                verdict(c, "B", r["R"] > 0 and r["t"] >= B_T, "R=%.1f n=%d t=%.2f" % (r["R"], r["n"], r["t"]), "C")
                if c["stage"] != "C": c.pop("day", None); c.pop("tr", None)
            store(pod, st)
        cs = sorted([c for c in mine("C") if bool(c.get("seen")) == seen], key=lambda c: -c["res"]["B"]["t"])
        per = go(cs, [c["tag"] for c in cs], periods_of(cs[0], "C", hist)) if cs else None
        if per:
            for c in cs:
                r = merge(per, c["tag"]) or void; c["res"]["C"] = slim(r); c["start"] = hist.get(sym)
                i = len(st["ledger"]) + 1; a = lond_alpha(i, sum(x["ok"] for x in st["ledger"])); p = 1 - NormalDist().cdf(r["t"])
                ok = r["R"] > 0 and p <= a
                st["ledger"].append(dict(sym=sym, tag=c["tag"], p=p, alpha=a, ok=ok))
                c["day"] = dict(c.get("day", {}), **r["day"]); c["tr"] = sorted(c.get("tr", []) + r["tr"])
                verdict(c, "C", ok, "R=%.1f n=%d t=%.2f p=%.4f seuil=%.4f (test %d)" % (r["R"], r["n"], r["t"], p, a, i), "D")
                if not ok and r["R"] > 0 and r["t"] >= WATCH_T: c["stage"] = "VEILLE"
                elif not ok: c.pop("day", None); c.pop("tr", None)
            store(pod, st)
    for c in sorted(mine("D"), key=lambda c: -c["res"]["C"]["t"]):
        w = max(((corr(c["day"], o["day"]), o["sym"] + " " + o["tag"]) for o in list(st["cands"].values()) + list((other or {}).get("cands", {}).values()) if o["stage"] == "DEMO"), default=(0.0, "-"))
        verdict(c, "D", w[0] < MAX_CORR, "corr max %.2f avec %s" % w, "DEMO")
        store(pod, st)


def report():
    L = ["# Funnel F55 : " + time.strftime("%Y-%m-%d %H:%M"), ""]; book = []
    for pod in INST:
        if not os.path.exists(path(pod)): L.append("Pod %s : pas encore d'etat." % pod); continue
        st = load(pod); cs = list(st["cands"].values()); cnt = {}
        for c in cs: cnt[c["stage"]] = cnt.get(c["stage"], 0) + 1
        L += ["## Pod %s" % pod, "%d candidats, %d tests en C" % (len(cs), len(st["ledger"])), "", "| etape | nombre |", "|---|---|"] + ["| %s | %d |" % x for x in sorted(cnt.items())] + [""]
        for s in ("DEMO", "VEILLE", "D", "C", "B", "PANNE"):
            for c in cs:
                if c["stage"] == s: L.append("- **%s** %s `%s` : %s" % (s, c["sym"], c["tag"], c["why"]))
                if c["stage"] == s == "DEMO": book.append(dict(pod=pod, sym=c["sym"], tag=c["tag"], res=c["res"]))
        L.append("")
    open(os.path.join(RES, "funnel_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump(book, open(os.path.join(RES, "funnel_book.json"), "w"), indent=1)
    print("\n".join(L))


class FakeRunner:
    """marche simule : chaque triplet a un edge vrai fixe ; la selection ajoute de la chance en periode SEL."""
    def __init__(self, edge, seed, luck=0.25): self.edge, self.rs, self.luck, self.down = edge, random.Random(seed), luck, False
    def intake(self, sym):
        out = []
        for _ in range(20):
            g = {k: self.rs.choice(v) for k, v in SPACE55.items()}; out.append([tag_of(canon(g)), 1.0, 300])
        return out
    def run(self, sym, tags, periods):
        out = {}
        for k, p in enumerate(periods):
            out[k] = {}
            for t in tags:
                if self.down: continue
                mu = self.edge(triplet(t)) + (self.luck if periods == SEL else 0)
                f = lambda x: int(x[:4]) + (int(x[5:7]) - 1) / 12
                N = round(75 * (f(p[1]) - f(p[0])))         # 75 jours actifs par an
                y0 = int((f(p[0]) - 1970) * 365); day = {str(y0 + 4 * q): (self.rs.gauss(mu, 1.3)) for q in range(N)}
                v = list(day.values()); m = sum(v) / N; sd = math.sqrt(sum((x - m) ** 2 for x in v) / (N - 1))
                out[k][t] = dict(R=sum(v), R2=sum(v) - 0.04 * N, dd=5.0, n=N, t=m / sd * math.sqrt(N), day=day, tr=[])
        return out


def selftest():
    import contextlib, io
    HIST = {} if "court" in sys.argv else {"SIM": 2012}
    print("historique simule :", "2018+" if not HIST else "2012+")
    def play(edge, seed, steps=20, luck=0.25, h=HIST):
        st = dict(cands={}, ledger=[]); r = FakeRunner(edge, seed, luck)
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(steps): step("x", "SIM", r, st, store=lambda *a: None, hist=h)
        return st
    zero = [play(lambda t: 0.0, s) for s in range(100)]
    nd = [sum(c["stage"] == "DEMO" for c in z["cands"].values()) for z in zero]
    print("sans edge   : %d candidats, %d arrives en C, %d en DEMO ; %d flux sur 100 avec au moins un faux" % (
        sum(len(z["cands"]) for z in zero), sum(len(z["ledger"]) for z in zero), sum(nd), sum(x > 0 for x in nd)))
    for e in (0.05, 0.10, 0.20, 0.30):
        good = lambda t, e=e: e if int(t.split("-")[0]) % 10 == 0 else 0.0
        a = b = f = 0
        for s in range(30):
            for c in play(good, 1000 + s)["cands"].values():
                g = good(c["tri"]) > 0; a += g; b += g and c["stage"] == "DEMO"; f += (not g) and c["stage"] == "DEMO"
        print("edge +%.2f R/jour actif sur ~10%% des triplets : %d bons sur %d trouves (%.0f%%), %d faux" % (e, b, a, 100 * b / a, f))
    st = dict(cands={}, ledger=[]); r = FakeRunner(lambda t: 0.3, 1); r.down = True
    with contextlib.redirect_stdout(io.StringIO()):
        step("x", "SIM", r, st, store=lambda *a: None, hist=HIST)
        assert all(c["stage"] == "A" and c["fail"] == 0 for c in st["cands"].values())
        r.down = False; step("x", "SIM", r, st, store=lambda *a: None, hist=HIST)
    assert any(c["stage"] == "DEMO" for c in st["cands"].values())
    print("panne puis reprise : OK")


def seed(pod):
    from holdout_2021_2022 import SYMS72
    st = load(pod); k = 0
    for s, l in json.load(open(os.path.join(RES, "holdout_candidates.json"))).items():
        if (s in SYMS72) == (pod == "72"): k += sum(add(st, s, t, seen=True) for t in l)
    save(pod, st); print("%d candidats du holdout ajoutes" % k)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]: selftest()
    elif a[:1] == ["report"]: report()
    elif a[:1] == ["step"] and len(a) == 3 and a[1] in INST:
        if not os.path.exists(path(a[1])): seed(a[1])
        step(a[1], a[2], PodRunner(a[1]), load(a[1]), other=load("p2" if a[1] == "72" else "72")); report()
        import prop; prop.main()
    elif a[:1] == ["seed"] and len(a) == 2 and a[1] in INST: seed(a[1])
    else: print(__doc__)
