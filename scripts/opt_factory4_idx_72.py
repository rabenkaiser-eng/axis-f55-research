#!/usr/bin/env python3
"""opt_factory.py RND_START N MODE [NB_ROUNDS] — manches en mode optimisation (compile locale, run pod)."""
import sys, os, time, subprocess

# acces : POD_HOST, POD_KEY, PORT_72
HOST = "root@" + os.environ["POD_HOST"]; KEY = os.path.expanduser(os.environ["POD_KEY"]); PORT = os.environ["PORT_72"]
SSH = ["ssh", "-i", KEY, "-p", PORT, "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=60", HOST]
SCP = ["scp", "-q", "-i", KEY, "-P", PORT, "-o", "StrictHostKeyChecking=no"]
TPL = "C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5"
MQ5 = "C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_g72.mq5"
EX5 = "C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_g72.ex5"
LOG = "C:/EAFarm/opt_factory4_idx_72.log"
INSTS = ["i1500", "i1501", "i1502"]
WPI = [".wpi30", ".wpi31", ".wpi32"]
DISP = ["99", "98", "97"]

def log(msg):
    line = "[%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    open(LOG, "a").write(line + "\n")

def sh(cmd, timeout=300):
    r = subprocess.run(SSH + [cmd], capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr


def spec2tag(spec):
    d = dict(kv.split("=", 1) for kv in spec.split(";") if "=" in kv)
    return "F%s_L%s_l%s_T%.0f_t%.0f_R%s_V%s_S%s_D%s_A%s_O%.2f_X%s_P%.2f_Q%.2f_TR%s_H%s" % (
        d["InpFam"], d["InpLook"], d["InpLook2"], float(d["InpThr"]), float(d["InpThr2"]),
        d["InpTrend"], d["InpVolF"], d["InpSess"], d["InpDir"], d["InpAtrPer"],
        float(d["InpOffset"]), d["InpRev"], float(d["InpSLMult"]), float(d["InpTPMult"]), d.get("InpTrail", 0), d.get("InpHold", 96))

def compile_deploy(genes):
    tpl = open(TPL, encoding="utf-8", errors="ignore").read()
    i = tpl.index("string GENES[]={"); j = tpl.index("};", i)
    src = tpl[:i] + "string GENES[]={" + ",".join('"%s"' % g for g in genes) + "}" + tpl[j+1:]
    open(MQ5, "w", encoding="utf-8").write(src)
    if os.path.exists(EX5): os.remove(EX5)
    subprocess.run(["cmd", "/c", r"C:\EAFarm\MT5\IMPLAB\MetaEditor64.exe /compile:C:\EAFarm\MT5\IMPLAB\MQL5\Experts\eepeek\AXIS_V5_OPT_g72.mq5 /log"], capture_output=True, timeout=120)
    if not os.path.exists(EX5): raise RuntimeError("compile fail")
    for inst in INSTS:
        subprocess.run(SCP + [EX5, HOST + ":/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % inst], check=True)
    sh("cd /root/mt5 && for i in %s; do (cd inst/$i && rm -f MQL5/Experts/eepeek/*.mq5 && find MQL5 -exec touch -d '2026-12-12 20:00' {} + 2>/dev/null); done; echo ok" % " ".join(INSTS))

def survivors(tdir):
    """tags encore vivants : R net > 0 et n >= 10 dans CHAQUE cellule deja jouee. Les autres auront fitness 0 quoi qu il arrive."""
    subprocess.run(SCP + [os.path.join(os.path.dirname(os.path.abspath(__file__)), "funnel_pod.py"), HOST + ":/root/mt5/funnel_pod.py"], check=True)
    out = sh("cd /root/mt5 && python3 funnel_pod.py alive traces_%s && cat alive.txt" % tdir, timeout=900).splitlines()
    head = [l for l in out if l.startswith("ALIVE ")]
    if not head: raise RuntimeError("alive : " + " ".join(out)[-200:])
    return int(head[0].split()[2]), set(l for l in out if l.startswith("F"))

def round_(rnd, n, mode):
    t0 = time.time()
    for k in range(40):         # restes d une manche interrompue ou d un test : 10 min max
        _o = sh("pgrep -f '[s]tagger_run|[o]pt_pod2' || true")
        _busy = [l for l in _o.splitlines() if ("stagger_run" in l or "opt_pod2" in l) and "pgrep" not in l]
        if not _busy: break
        time.sleep(15)
    else: log("round %d: des testeurs tournent encore sur le pod" % rnd)
    if mode == "multi":
        SYMS = "USATECHIDXUSD USSC2000IDXUSD USA500IDXUSD DEUIDXEUR XAUUSD"
        cmd = ("cd /root/mt5 && : > jobs_opt.txt; for S in " + SYMS + "; do python3 evolve_gen.py %d %d wide_$S >> jobs_opt.txt 2>>factory.log; done; python3 gen_expected.py jobs_opt.txt > expected.txt && echo JOBSOK $(wc -l < jobs_opt.txt)" % (rnd, n))
        out = sh(cmd, timeout=2400)
    else:
        out = sh("cd /root/mt5 && python3 evolve_gen.py %d %d %s > jobs_opt.txt 2>>factory.log && python3 gen_expected.py jobs_opt.txt > expected.txt && echo JOBSOK $(wc -l < jobs_opt.txt)" % (rnd, n, mode), timeout=1200)
    if "JOBSOK" not in out:
        log("round %d: evolve_gen FAIL %s" % (rnd, out[-200:])); return False
    jobs = sh("cat /root/mt5/jobs_opt.txt")
    genes = []; cells = []; sym_tags = {}
    for l in jobs.splitlines():
        p = l.strip().split("|")
        if len(p) < 6: continue
        tg = spec2tag(p[5])
        if tg not in genes: genes.append(tg)
        sym_tags.setdefault(p[2], [])
        if tg not in sym_tags[p[2]]: sym_tags[p[2]].append(tg)
        c = (p[2], p[3], p[4])
        if c not in cells: cells.append(c)
    log("round %d %s: %d genes, %d cellules" % (rnd, mode, len(genes), len(cells)))
    compile_deploy(genes)
    N = len(genes)
    tdir = "" if mode == "wide" else "spec"
    if tdir:
        sh("rm -rf /root/mt5/traces_spec && mkdir -p /root/mt5/traces_spec", timeout=120)
    prune = bool(tdir) and len(set(c[0] for c in cells)) == 1
    for ic, (sym, d1, d2) in enumerate(cells):
        stags = sym_tags.get(sym, [])
        S0 = genes.index(stags[0]) if stags else 0
        Nc = len(stags) if stags else N
        sh("cd /root/mt5 && rm -f " + " ".join("/root/opt_pod_%s.done" % i for i in INSTS) + " && setsid nohup bash /root/stagger_run.sh %s %s %s %d %s %d > /dev/null 2>&1 < /dev/null & sleep 1; echo started" % (sym, d1, d2, Nc, tdir, S0))
        ok = 0
        for k in range(800):
            time.sleep(5)                    # polling espace (3 s -> 5 s) : moins de churn SSH, detection < 5 s
            out = sh("cat " + " ".join("/root/opt_pod_%s.done" % i for i in INSTS) + " 2>/dev/null")
            if out.count("OPTPOD_DONE") >= 3:
                ok = 3; break
        log("  cell %s %s-%s : %d/3 chunks done" % (sym, d1, d2, ok))
        if ok < 3:
            log("round %d INCOMPLET : pas de score ecrit" % rnd); return False
        if prune:
            seen, alive = survivors(tdir)
            if not seen:                          # terminal en panne (0 trace) : rejoue la cellule une fois (parse_vide.md)
                log("  cell %s %s : 0 trace — retry (terminal en panne ?)" % (sym, d1))
                sh("cd /root/mt5 && rm -f " + " ".join("/root/opt_pod_%s.done" % i for i in INSTS) + " && setsid nohup bash /root/stagger_run.sh %s %s %s %d %s %d > /dev/null 2>&1 < /dev/null & sleep 1; echo started" % (sym, d1, d2, Nc, tdir, S0))
                ok = 0
                for k in range(800):
                    time.sleep(5)            # idem : retry de cellule, polling espace
                    out = sh("cat " + " ".join("/root/opt_pod_%s.done" % i for i in INSTS) + " 2>/dev/null")
                    if out.count("OPTPOD_DONE") >= 3:
                        ok = 3; break
                if ok >= 3:
                    seen, alive = survivors(tdir)
            if not seen:
                log("round %d SANS TRACE sur %s : pas de score ecrit" % (rnd, d1)); return False
            log("  prune : %d vivants / %d" % (len(alive), Nc))
            if len(alive) < 3:                       # symbole mort : <3 survivants -> cellules restantes sautees (gain ~50-70%% du round)
                log("  round %d : symbole mort (%d vivants) — cellules restantes sautees" % (rnd, len(alive)))
                break
            if ic < len(cells) - 1 and len(alive) < Nc:
                keep = [g for g in genes if g in alive]
                keep += [g for g in genes if g not in alive][:max(0, 60 - len(keep))]   # assez de genes pour 3 chunks
                genes = keep; sym_tags[sym] = keep; compile_deploy(genes)
    out = sh("cd /root/mt5 && rm -f scores_v2.jsonl && python3 score_v2.py %s >> factory.log 2>&1; cat scores_v2.jsonl >> scores.jsonl; python3 /root/add_scores.py; echo SCORED $(wc -l < scores_v2.jsonl) total=$(wc -l < scores.jsonl)" % tdir)
    log("round %d fini en %.0fs | %s" % (rnd, time.time()-t0, out.strip()[-100:].replace("\n", " ")))
    return True

if __name__ == "__main__":
    rnd0 = int(sys.argv[1]); n = int(sys.argv[2]); mode = sys.argv[3] if len(sys.argv) > 3 else "wide"
    nb = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    for k in range(nb):
        try:
            round_(rnd0 + k, n, mode)
        except Exception as e:
            log("round %d ERREUR %s" % (rnd0 + k, e))
        time.sleep(2)
