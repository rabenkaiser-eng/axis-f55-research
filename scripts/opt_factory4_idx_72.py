#!/usr/bin/env python3
"""opt_factory.py RND_START N MODE [NB_ROUNDS] — manches en mode optimisation (compile locale, run pod)."""
import sys, os, time, subprocess

KEY = os.path.expanduser("~/<SSH_KEY>")
SSH = ["ssh", "-i", KEY, "-p", "<PORT_72>", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=60", "root@<POD_HOST>"]
SCP = ["scp", "-q", "-i", KEY, "-P", "<PORT_72>", "-o", "StrictHostKeyChecking=no"]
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
        subprocess.run(SCP + [EX5, "root@<POD_HOST>:/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % inst], check=True)
    sh("cd /root/mt5 && for i in %s; do (cd inst/$i && rm -f MQL5/Experts/eepeek/*.mq5 && find MQL5 -exec touch -d '2026-12-12 20:00' {} + 2>/dev/null); done; echo ok" % " ".join(INSTS))

def round_(rnd, n, mode):
    t0 = time.time()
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
    for (sym, d1, d2) in cells:
        stags = sym_tags.get(sym, [])
        S0 = genes.index(stags[0]) if stags else 0
        Nc = len(stags) if stags else N
        sh("cd /root/mt5 && rm -f /root/opt_pod_*.done && setsid nohup bash /root/stagger_run.sh %s %s %s %d %s %d > /dev/null 2>&1 < /dev/null & sleep 1; echo started" % (sym, d1, d2, Nc, tdir, S0))
        ok = 0
        for k in range(400):
            time.sleep(3)
            out = sh("cat /root/opt_pod_*.done 2>/dev/null")
            if out.count("OPTPOD_DONE") >= 3:
                ok = 3; break
        log("  cell %s %s-%s : %d/3 chunks done" % (sym, d1, d2, ok))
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
