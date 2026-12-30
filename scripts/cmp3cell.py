#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cmp3cell.py — compare clean-book F31 sleeves + top F55 sur les 3 MEMES cellules (MT5).
Reutilise le harness oos_book (compile book EA -> inst i1503 du pod 72 -> traces)."""
import subprocess, os, time, json, re, sys, pickle

KEY = os.path.expanduser("~/<SSH_KEY>")
PORT = "<PORT_72>"; HOST = "root@<POD_HOST>"
IMPLAB = "C:/EAFarm/MT5/IMPLAB"
TPL = IMPLAB + "/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5"
MQ5 = IMPLAB + "/MQL5/Experts/eepeek/AXIS_V5_CMP3.mq5"
EX5 = MQ5[:-4] + ".ex5"
INST = "i1503"; WPI = ".wpi33"; DISP = "97"
CELLS = [("2019.01.01","2021.01.01"),("2023.01.01","2025.01.01"),("2025.01.01","2026.09.30")]

def sh(cmd, timeout=900):
    r = subprocess.run(["ssh","-i",KEY,"-p",PORT,"-o","StrictHostKeyChecking=no",HOST,cmd],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr

def compile_deploy(genes):
    tpl = open(TPL, encoding="utf-8", errors="ignore").read()
    i = tpl.index("string GENES[]={"); j = tpl.index("};", i)
    src = tpl[:i] + "string GENES[]={" + ",".join('"%s"' % g for g in genes) + "}" + tpl[j+1:]
    open(MQ5, "w", encoding="utf-8").write(src)
    if os.path.exists(EX5): os.remove(EX5)
    subprocess.run(["cmd","/c",r"C:\EAFarm\MT5\IMPLAB\MetaEditor64.exe /compile:C:\EAFarm\MT5\IMPLAB\MQL5\Experts\eepeek\AXIS_V5_CMP3.mq5 /log"],
                   capture_output=True, timeout=180)
    if not os.path.exists(EX5): raise RuntimeError("compile fail")
    subprocess.run(["scp","-q","-i",KEY,"-P",PORT,"-o","StrictHostKeyChecking=no",EX5,
                    "%s:/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % (HOST, INST)], check=True)
    print("deployed K=%d" % len(genes), flush=True)
    return len(genes)

def get_tags():
    tags = []
    sels = pickle.load(open("tmp_pf_selections.pkl","rb"))
    try:
        imp = pickle.load(open("tmp_pf_improved.pkl","rb"))
        for k,v in imp.items(): sels[k]=v['sel']
    except Exception: pass
    book = sels['deep_cap2_rdd']
    for tag,sym in book:
        if tag not in tags: tags.append(tag)
    print("book F31 tags:", len(tags), flush=True)
    # top F55 cells=3 from both pods
    for port in ("<PORT_72>","<PORT_P2>"):
        r = subprocess.run(["ssh","-i",KEY,"-p",port,"-o","StrictHostKeyChecking=no",HOST,
            "python3 - <<'E'\nimport json\nbest={}\nfor l in open('/root/mt5/scores.jsonl',errors='ignore'):\n  try: d=json.loads(l)\n  except Exception: continue\n  if not d.get('tag','').startswith('F55_'): continue\n  if d.get('cells')!=3: continue\n  t=d['tag']\n  if t not in best or (d.get('fitness') or 0)>(best[t].get('fitness') or 0): best[t]=d\nfor d in sorted(best.values(),key=lambda x:-(x.get('fitness') or 0))[:30]:\n  print(d['tag'])\nE"], capture_output=True, text=True, timeout=300)
        for l in r.stdout.splitlines():
            l=l.strip()
            if l.startswith("F55_") and l not in tags: tags.append(l)
    print("total tags:", len(tags), flush=True)
    return tags

def main():
    tags = get_tags()
    open("cmp3cell_tags.txt","w").write("\n".join(tags))
    # symbols: cells' symbols come from trajectory: run on the symbols of interest
    syms = ["USA500IDXUSD","USA30IDXUSD","USATECHIDXUSD","USSC2000IDXUSD","XAUUSD","EURUSD",
            "GBRIDXGBP","DEUIDXEUR","FRAIDXEUR","LIGHTCMDUSD","USDJPY","EURGBP","GBPJPY","NZDJPY",
            "GBPUSD","EURJPY"]
    K = compile_deploy(tags)
    out = {}
    for ci,(d1,d2) in enumerate(CELLS):
        sh("rm -rf /root/mt5/traces_cmp && mkdir -p /root/mt5/traces_cmp", timeout=120)
        for sym in syms:
            cmd = ("TDIR=cmp bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -2"
                   % (sym, d1, d2, K-1, INST, WPI, DISP))
            t0=time.time()
            try:
                r = sh(cmd, timeout=1000)
            except Exception as e:
                r = "TIMEOUT/ERR %s" % e
            print("  cell%d %s %.0fs %s" % (ci, sym, time.time()-t0, r.strip().split("\n")[-1][:60]), flush=True)
        # fetch traces
        subprocess.run(["bash","-c","ssh -i %s -p %s -o StrictHostKeyChecking=no %s 'tar -C /root/mt5 -cf - traces_cmp' 2>/dev/null | tar -C C:/EAFarm -xf - || true" % (KEY, PORT, HOST)], timeout=600)
        # move dir with cell index
        dst = "cmp3_traces_c%d" % ci
        if os.path.isdir(dst):
            subprocess.run(["bash","-c","rm -rf C:/EAFarm/%s" % dst])
        if os.path.isdir("C:/EAFarm/traces_cmp"):
            os.rename("C:/EAFarm/traces_cmp", "C:/EAFarm/" + dst)
        print("cell%d fetched -> %s (%d files)" % (ci, dst, len(os.listdir("C:/EAFarm/"+dst)) if os.path.isdir(dst) else 0), flush=True)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
