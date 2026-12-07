import wave, numpy as np, json
WAV='/mnt/user-data/uploads/8f8fe8db-lazyj-tsuki-dialogo-completo-duas-vozes.wav'
w=wave.open(WAV,'rb'); sr=w.getframerate()
x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
hop=int(0.02*sr); win=int(0.04*sr)
nf=(len(x)-win)//hop
rms=np.array([np.sqrt((x[i*hop:i*hop+win]**2).mean()) for i in range(nf)])
thr=max(rms.max()*0.06, np.percentile(rms,30)*2.5)
v=rms>thr
sm=v.copy()
for i in range(len(v)): sm[i]=v[max(0,i-4):i+5].any()
segs=[];s=None
for i,val in enumerate(sm):
    if val and s is None: s=i
    if not val and s is not None:
        if (i-s)*hop/sr>0.30: segs.append([s*hop/sr,i*hop/sr])
        s=None
if s is not None: segs.append([s*hop/sr,len(sm)*hop/sr])

# log-mel-ish feature per segment
def feat(sig):
    N=1024; H=256; F=[]
    for i in range(0,max(1,len(sig)-N),H):
        sp=np.abs(np.fft.rfft(sig[i:i+N]*np.hanning(N)))
        F.append(sp)
    if not F: return None
    S=np.array(F).mean(axis=0)
    freqs=np.fft.rfftfreq(N,1/sr)
    bands=[(60,150),(150,250),(250,400),(400,700),(700,1100),(1100,1700),(1700,2600),(2600,4000),(4000,6000),(6000,11000)]
    vec=np.array([np.log(S[(freqs>=a)&(freqs<b)].mean()+1e-9) for a,b in bands])
    return vec-vec.mean()

F=[]; keep=[]
for a,b in segs:
    f=feat(x[int(a*sr):int(b*sr)])
    if f is not None: F.append(f); keep.append([a,b])
F=np.array(F); segs=keep
# k-means k=2
rng=np.random.default_rng(0)
c=F[[int(np.argmin(F[:,0])), int(np.argmax(F[:,0]))]].copy()
for _ in range(60):
    d=((F[:,None,:]-c[None,:,:])**2).sum(axis=2)
    lab=d.argmin(axis=1)
    for k in range(2):
        if (lab==k).any(): c[k]=F[lab==k].mean(axis=0)
# which cluster is the deeper voice: more energy in low bands
low=[F[lab==k][:,:3].mean() for k in range(2)]
deep = int(np.argmax(low))
names=['','']; names[deep]='lazyj'; names[1-deep]='tsuki'
sep=float(np.linalg.norm(c[0]-c[1]))
spread=float(np.mean([np.linalg.norm(F[i]-c[lab[i]]) for i in range(len(F))]))
out=[]
for (a,b),k in zip(segs,lab):
    out.append({'start':round(a,2),'end':round(b,2),'speaker':names[k]})
# merge adjacent same-speaker segments separated by < 0.35s
merged=[out[0]]
for s in out[1:]:
    if s['speaker']==merged[-1]['speaker'] and s['start']-merged[-1]['end']<0.35:
        merged[-1]['end']=s['end']
    else: merged.append(s)
json.dump({'segments':merged,'separation':sep,'spread':spread,'duration':len(x)/sr}, open('timeline.json','w'), indent=1)
print(f'separação entre vozes: {sep:.2f} | dispersão interna: {spread:.2f} | rácio {sep/spread:.2f}')
print(f'{len(merged)} turnos:')
for s in merged: print(f"  {s['start']:6.2f}-{s['end']:6.2f}  {s['end']-s['start']:5.2f}s  {s['speaker']}")
