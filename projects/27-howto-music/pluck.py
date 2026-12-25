"""How plucky each of the Crafter's 12 touches is, over every recording from E2 to B4.

    spike   the loudest moment of the pluck over the ring that follows
    snap    what the pluck has above 1.5 kHz, over that ring
    fade    how much of the ring is gone a second later

    .venv\\Scripts\\python projects\\27-howto-music\\pluck.py
"""
import numpy as np
from scipy import signal
from continuo import SR
from continuo.sampler import CRAFTER,Instrument
from touches import touches
db=lambda v:20*np.log10(v+1e-9); rms=lambda a:np.sqrt(np.mean(a**2))
hp=signal.butter(4,1500,'high',fs=SR,output='sos')
def one(g,k,v):
    a=g.note(k,v,2.0); a=a.mean(axis=1) if a.ndim==2 else a
    a=np.pad(a,(0,max(0,int(1.6*SR)-len(a))))
    on=int(np.argmax(abs(a)>abs(a[:int(.2*SR)]).max()*.1)); a=a[on:]
    body=rms(a[int(.15*SR):int(.45*SR)]); h=signal.sosfiltfilt(hp,a)
    return (db(abs(a[:int(.05*SR)]).max()/body), db(rms(h[:int(.03*SR)])/body), db(body/rms(a[int(1.0*SR):int(1.3*SR)])))
regs={"low E2-A3":range(40,58),"high A#3-B4":range(58,72)}
res={}
for i,(lo,hi) in enumerate(touches(),1):
    v=(lo+hi)//2; g=Instrument(CRAFTER,extend=False,tight=True,layer=v,keyswitched=True)
    for r,ks in regs.items(): res[r,i]=np.array([one(g,k,v) for k in ks])
for r in regs:
    M=np.array([np.median(res[r,i],axis=0) for i in range(1,13)]); W=np.array([np.percentile(res[r,i],90,axis=0) for i in range(1,13)])
    z=((M-M.mean(0))/M.std(0)); zw=((W-W.mean(0))/W.std(0))
    print(f"\n{r}: median (worst 10%)  spike over ring | snap over ring | fade in a second | score, lower=less plucky")
    for i in range(12): print(f"{i+1:2d}  {M[i,0]:5.1f} ({W[i,0]:5.1f})  {M[i,1]:6.1f} ({W[i,1]:6.1f})  {M[i,2]:5.1f} ({W[i,2]:5.1f})  {z[i].mean():+.2f} worst {zw[i].mean():+.2f}")
    # robustness: how often each touch is among the three least plucky over random halves of the keys
    rng=np.random.default_rng(0); c=np.zeros(12); first=np.zeros(12)
    n=len(res[r,1])
    for _ in range(500):
        p=rng.choice(n,n//2,False); m=np.array([np.median(res[r,i][p],axis=0) for i in range(1,13)]); q=((m-m.mean(0))/m.std(0)).mean(1).argsort()
        c[q[:3]]+=1; first[q[0]]+=1
    print("in best three, % of random halves:",(c/5).round().astype(int),"best:",(first/5).round().astype(int))
