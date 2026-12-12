"""Align script phrases to the voiceover using detected pauses (no ASR available).
Each phrase end is snapped to a pause; DP minimises drift between speech-time share and text-weight share."""
import json, re, subprocess, sys
audio = sys.argv[1]
phr = [l.strip() for l in open("script.txt", encoding="utf8") if l.strip()]
out = subprocess.run(["ffmpeg","-hide_banner","-i",audio,"-af","silencedetect=noise=-35dB:d=0.25","-f","null","-"],capture_output=True,text=True).stderr
ss=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",out)]; se=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",out)]
dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",audio],capture_output=True,text=True).stdout)
START=1.25
pauses=[(s,e) for s,e in zip(ss,se) if s>START+0.1]
END=pauses[-1][0] if pauses[-1][1]>=dur-0.05 else dur
pauses=[p for p in pauses if p[0]<END-0.05]
def w(t):
    t=re.sub(r"[\s।,?—‘’“”;\-.]","",t)
    return sum(0.55 if c.isascii() else 1.0 for c in t)
W=[w(p) for p in phr]; tot=sum(W)
cum=[0];[cum.append(cum[-1]+x) for x in W]
# speech-time function: cumulative voiced time up to t
def voiced(t):
    v=t-START
    for s,e in pauses:
        if e<=t: v-=(e-s)
        elif s<t: v-=(t-s)
    return v
VT=voiced(END)
P=len(pauses); N=len(phr)
INF=1e18
# DP over phrase-end positions: each phrase's voiced duration should match its text weight
rate=VT/tot
bounds=[(START,START)]+pauses  # index 0 = start sentinel
def cost(i,j,k):
    a=bounds[i][1]; b=pauses[j-1][0] if j<=P else END
    d=voiced(b)-voiced(a); e=W[k]*rate
    gap=(pauses[j-1][1]-pauses[j-1][0]) if j<=P else 0.5
    return (d-e)**2/e - 0.6*gap
M=P+1  # positions 1..P are pauses, M is END
dp=[[INF]*(M+1) for _ in range(N+1)]; bk=[[0]*(M+1) for _ in range(N+1)]
dp[0][0]=0
for k in range(1,N+1):
    for j in range(1,M+1):
        if (k==N)!=(j==M): continue
        for i in range(j):
            if dp[k-1][i]<INF:
                c=dp[k-1][i]+cost(i,j,k-1)
                if c<dp[k][j]: dp[k][j]=c; bk[k][j]=i
ends=[]; j=M
for k in range(N,0,-1): ends.append(j); j=bk[k][j]
ends=ends[::-1]
res=[]; t0=START
for k,p in enumerate(phr):
    j=ends[k]; t1=pauses[j-1][0] if j<=P else END
    res.append({"text":p,"start":round(t0,3),"end":round(t1,3)})
    if j<=P: t0=pauses[j-1][1]
json.dump({"duration":dur,"phrases":res},open("timing.json","w",encoding="utf8"),ensure_ascii=False,indent=1)
for r in res: print(f"{r['start']:7.2f} {r['end']:7.2f}  {r['text'][:60]}")

# ---- word timings inside each phrase (voiced time split by text weight, pauses skipped) ----
def unvoiced(v):  # inverse of voiced()
    t=START; rem=v
    for s,e in pauses:
        if s<=t: continue
        if t+rem<=s: return t+rem
        rem-=(s-t); t=e
    return t+rem
words=[]
for k,r in enumerate(res):
    toks=r["text"].replace("—","— ").split()
    ws=[max(w(x),0.8) for x in toks]; tw=sum(ws)
    v0=voiced(r["start"]); v1=voiced(r["end"]); acc=0
    for x,wt in zip(toks,ws):
        a=unvoiced(v0+(v1-v0)*acc/tw); acc+=wt; b=unvoiced(v0+(v1-v0)*acc/tw)
        words.append({"p":k,"w":x,"s":round(max(a,r["start"]),3),"e":round(min(b,r["end"]),3)})
json.dump({"duration":dur,"phrases":res,"words":words},open("timing.json","w",encoding="utf8"),ensure_ascii=False,indent=1)
