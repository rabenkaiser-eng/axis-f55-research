#!/usr/bin/env python3
import subprocess, os, json, time, math, re, collections
KEY=os.path.expanduser("~/<SSH_KEY>"); PORT="<PORT_72>"; HOST="root@<POD_HOST>"
IMPLAB="C:/EAFarm/MT5/IMPLAB"
TPL=IMPLAB+"/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5"
MQ5=IMPLAB+"/MQL5/Experts/eepeek/AXIS_V5_MEASC.mq5"; EX5=MQ5[:-4]+".ex5"
INST="i1503"; WPI=".wpi33"; DISP="97"
CELLS=[("2019.01.01","2021.01.01"),("2023.01.01","2025.01.01"),("2025.01.01","2026.09.30")]
def sh(cmd,t=900):
    r=subprocess.run(["ssh","-i",KEY,"-p",PORT,"-o","StrictHostKeyChecking=no",HOST,cmd],capture_output=True,text=True,timeout=t)
    return r.stdout+r.stderr
def deploy(tags):
    tpl=open(TPL,encoding="utf-8",errors="ignore").read()
    i=tpl.index("string GENES[]={"); j=tpl.index("};",i)
    src=tpl[:i]+"string GENES[]={"+",".join('"%s"'%g for g in tags)+"}"+tpl[j+1:]
    open(MQ5,"w",encoding="utf-8").write(src)
    if os.path.exists(EX5): os.remove(EX5)
    subprocess.run(["cmd","/c",r"C:\EAFarm\MT5\IMPLAB\MetaEditor64.exe /compile:C:\EAFarm\MT5\IMPLAB\MQL5\Experts\eepeek\AXIS_V5_MEASC.mq5 /log"],capture_output=True,timeout=180)
    if not os.path.exists(EX5): raise RuntimeError("compile fail")
    subprocess.run(["scp","-q","-i",KEY,"-P",PORT,"-o","StrictHostKeyChecking=no",EX5,"%s:/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5"%(HOST,INST)],check=True)

top=json.load(open("top20_72.json"))
out={}
for sym,tags in top.items():
    deploy(tags)
    sh("rm -rf /root/mt5/traces_cmpc && mkdir -p /root/mt5/traces_cmpc",120)
    for d1,d2 in CELLS:
        sh("TDIR=cmpc bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1"%(sym,d1,d2,len(tags)-1,INST,WPI,DISP), 1000)
    dst="measc_%s"%sym
    subprocess.run(["bash","-c","rm -rf %s"%dst])
    subprocess.run(["scp","-r","-q","-i",KEY,"-P",PORT,"-o","StrictHostKeyChecking=no","%s:/root/mt5/traces_cmpc"%HOST,dst],capture_output=True,timeout=300)
    # parse trades
    series=collections.defaultdict(dict)   # tag -> day -> sumR
    for f in os.listdir(dst) if os.path.isdir(dst) else []:
        if not f.endswith(".txt"): continue
        for line in open(os.path.join(dst,f), errors="ignore"):
            if not line.startswith("V5TRADE "): continue
            p=line.split()
            if len(p)<9: continue
            try:
                t=int(p[7][1:])//86400; r=float(p[4])
            except Exception: continue
            series[p[1]][t]=series[p[1]].get(t,0.0)+r
    # correlation matrix on union days
    days=sorted(set(d for s in series.values() for d in s))
    def corr(a,b):
        n=len(a); ma=sum(a)/n; mb=sum(b)/n
        va=sum((x-ma)**2 for x in a)/n; vb=sum((y-mb)**2 for y in b)/n
        if va<=0 or vb<=0: return None
        return sum((x-ma)*(y-mb) for x,y in zip(a,b))/n/math.sqrt(va*vb)
    tlist=sorted(series.keys())
    vecs=[[series[t].get(d,0.0) for d in days] for t in tlist]
    cs=[]
    for i in range(len(tlist)):
        for j in range(i+1,len(tlist)):
            c=corr(vecs[i],vecs[j])
            if c is not None: cs.append(c)
    cs.sort()
    out[sym]=dict(n_tags=len(tlist), days=len(days), pairs=len(cs),
                  mean=round(sum(cs)/len(cs),3) if cs else None,
                  med=round(cs[len(cs)//2],3) if cs else None,
                  p10=round(cs[int(len(cs)*0.1)],3) if cs else None,
                  p90=round(cs[int(len(cs)*0.9)],3) if cs else None,
                  min=round(cs[0],3) if cs else None, max=round(cs[-1],3) if cs else None)
    print(sym, out[sym], flush=True)
json.dump(out, open("corr_72.json","w"))
print("DONE")
