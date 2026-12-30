#!/usr/bin/env python3
import subprocess, os, time, pickle
KEY = os.path.expanduser("~/<SSH_KEY>")
PORT = "<PORT_72>"; HOST = "root@<POD_HOST>"
IMPLAB = "C:/EAFarm/MT5/IMPLAB"
TPL = IMPLAB + "/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5"
MQ5 = IMPLAB + "/MQL5/Experts/eepeek/AXIS_V5_CMPDC.mq5"
EX5 = MQ5[:-4] + ".ex5"
INST = "i1503"; WPI = ".wpi33"; DISP = "97"
JOBS = [("2023.01.01","2025.01.01",["GBRIDXGBP","DEUIDXEUR","USA30IDXUSD","FRAIDXEUR","LIGHTCMDUSD"]),
        ("2025.01.01","2026.09.30",["USATECHIDXUSD","USDJPY","GBRIDXGBP","USA30IDXUSD","FRAIDXEUR","LIGHTCMDUSD"])]
def sh(cmd, timeout=900):
    r = subprocess.run(["ssh","-i",KEY,"-p",PORT,"-o","StrictHostKeyChecking=no",HOST,cmd], capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr
def compile_deploy(genes):
    tpl = open(TPL, encoding="utf-8", errors="ignore").read()
    i = tpl.index("string GENES[]={"); j = tpl.index("};", i)
    src = tpl[:i] + "string GENES[]={" + ",".join('"%s"' % g for g in genes) + "}" + tpl[j+1:]
    open(MQ5, "w", encoding="utf-8").write(src)
    if os.path.exists(EX5): os.remove(EX5)
    subprocess.run(["cmd","/c",r"C:\EAFarm\MT5\IMPLAB\MetaEditor64.exe /compile:C:\EAFarm\MT5\IMPLAB\MQL5\Experts\eepeek\AXIS_V5_CMPDC.mq5 /log"], capture_output=True, timeout=180)
    if not os.path.exists(EX5): raise RuntimeError("compile fail")
    subprocess.run(["scp","-q","-i",KEY,"-P",PORT,"-o","StrictHostKeyChecking=no",EX5,"%s:/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % (HOST, INST)], check=True)
    print("deployed K=%d" % len(genes), flush=True)
    return len(genes)
def main():
    sels = pickle.load(open("tmp_pf_selections.pkl","rb"))
    try:
        imp = pickle.load(open("tmp_pf_improved.pkl","rb"))
        for k,v in imp.items(): sels[k]=v['sel']
    except Exception: pass
    tags=[]
    for t,s in sels['deep_cap2_rdd']:
        if t not in tags: tags.append(t)
    K = compile_deploy(tags)
    for ci,(d1,d2,syms) in enumerate(JOBS):
        sh("rm -rf /root/mt5/traces_cmpdc && mkdir -p /root/mt5/traces_cmpdc", timeout=120)
        for sym in syms:
            cmd = "TDIR=cmpdc bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1" % (sym, d1, d2, K-1, INST, WPI, DISP)
            t0=time.time()
            try: out = sh(cmd, timeout=1000)
            except Exception as e: out = "ERR %s" % e
            print("  j%d %s %s %.0fs %s" % (ci, sym, d1, time.time()-t0, out.strip()[-50:]), flush=True)
        dst="cmpdc_j%d" % ci
        subprocess.run(["bash","-c","rm -rf %s" % dst])
        r=subprocess.run(["scp","-r","-q","-i",KEY,"-P",PORT,"-o","StrictHostKeyChecking=no","%s:/root/mt5/traces_cmpdc" % HOST, dst],capture_output=True,text=True,timeout=600)
        print("scp ->", dst, r.stderr[-200:], flush=True)
    print("DONE", flush=True)
if __name__ == "__main__":
    main()
