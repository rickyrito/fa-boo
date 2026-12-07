import json, wave, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS = 1920,1080,30
WAV='/mnt/user-data/uploads/8f8fe8db-lazyj-tsuki-dialogo-completo-duas-vozes.wav'
tl=json.load(open('timeline.json')); segs=tl['segments']; DUR=tl['duration']
NF=int(math.ceil(DUR*FPS))
FB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
FM='/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
FL='/usr/share/fonts/truetype/google-fonts/Poppins-Light.ttf'

# ---------- audio envelope at frame rate ----------
w=wave.open(WAV,'rb'); sr=w.getframerate()
x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
env=np.zeros(NF)
for i in range(NF):
    a=int(i*sr/FPS); b=min(len(x), a+int(sr/FPS))
    if b>a: env[i]=np.sqrt((x[a:b]**2).mean())
env=env/ (env.max()+1e-9)
k=np.hanning(7); k/=k.sum()
env=np.convolve(env,k,mode='same')

# ---------- background ----------
def make_bg():
    top=np.array([14,38,40],dtype=np.float32); bot=np.array([30,22,18],dtype=np.float32)
    g=np.linspace(0,1,H)[:,None,None]
    bg=(top[None,None,:]*(1-g)+bot[None,None,:]*g)
    bg=np.repeat(bg,W,axis=1)
    yy,xx=np.mgrid[0:H,0:W]
    # warm pool of light behind the characters
    d=np.sqrt(((xx-W*0.5)/(W*0.62))**2+((yy-H*0.74)/(H*0.5))**2)
    pool=np.clip(1-d,0,1)**2.1
    bg+=pool[...,None]*np.array([92,64,26],dtype=np.float32)
    # vignette
    dv=np.sqrt(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)
    bg*=np.clip(1.18-0.52*dv**1.7,0,1)[...,None]
    rng=np.random.default_rng(7)
    bg+=rng.normal(0,3.1,(H,W,1))
    return Image.fromarray(np.clip(bg,0,255).astype(np.uint8))
BG=make_bg()

# ---------- sprites ----------
idx=json.load(open('assets/poses/index.json'))
def load(name,i,target_h):
    im=Image.open(f'assets/poses/{name}_{i}.png').convert('RGBA')
    s=target_h/im.height
    return im.resize((max(1,int(im.width*s)),target_h), Image.LANCZOS)
LAZ=[load('lazyj',i,560 if i!=4 else 380) for i in range(5)]
TSU=[load('tsuki',i,505 if i!=4 else 425) for i in range(5)]

def tint(im, bright):
    a=np.array(im).astype(np.float32)
    a[...,:3]*=bright
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
CACHE={}
def sprite(name,i,bright,scale):
    key=(name,i,round(bright,2),round(scale,3))
    if key in CACHE: return CACHE[key]
    base=(LAZ if name=='lazyj' else TSU)[i]
    im=tint(base,bright)
    if abs(scale-1)>1e-3:
        im=im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))), Image.LANCZOS)
    if len(CACHE)<4000: CACHE[key]=im
    return im

# ---------- who speaks at frame f ----------
# pose per measured speech block, so nobody freezes during a long turn
def blocks_of(wavx, sr):
    hop=int(0.02*sr); win=int(0.04*sr); nf=(len(wavx)-win)//hop
    r=np.array([np.sqrt((wavx[i*hop:i*hop+win]**2).mean()) for i in range(nf)])
    thr=max(r.max()*0.06, np.percentile(r,30)*2.5); v=r>thr
    sm=v.copy()
    for i in range(len(v)): sm[i]=v[max(0,i-4):i+5].any()
    out=[]; s=None
    for i,val in enumerate(sm):
        if val and s is None: s=i
        if not val and s is not None:
            if (i-s)*hop/sr>0.30: out.append((s*hop/sr,i*hop/sr))
            s=None
    if s is not None: out.append((s*hop/sr,len(sm)*hop/sr))
    return out
BLOCKS=blocks_of(x,sr)
def who(t):
    for s in segs:
        if s['start']-0.12 <= t <= s['end']+0.12: return s['speaker']
    return None
L_CYCLE=[4,4,0,3,0,1,3,0,3,1,0,3]
T_CYCLE=[0,3,1,3]
pose=[0]*NF; pose_t=[0]*NF
cl=ct=0; last_l=4; last_t=0
for bi,(a,b) in enumerate(BLOCKS):
    sp=who((a+b)/2)
    if sp=='lazyj':
        p=L_CYCLE[cl%len(L_CYCLE)] if a>8.5 or cl>1 else 4
        if a>8.5 and p==4: p=0
        cl+=1; last_l=p
    elif sp=='tsuki':
        p=T_CYCLE[ct%len(T_CYCLE)]; ct+=1; last_t=p
    for f in range(int(a*FPS), min(NF,int(math.ceil(b*FPS)))):
        if sp=='lazyj': pose[f]=last_l; pose_t[f]=last_t
        elif sp=='tsuki': pose_t[f]=last_t; pose[f]=last_l
hl=4; ht=0
for f in range(NF):
    if pose[f]: hl=pose[f]
    else: pose[f]=hl
    hl=pose[f]
    if pose_t[f]: ht=pose_t[f]
    else: pose_t[f]=ht
    ht=pose_t[f]
spk=[None]*NF
for s in segs:
    for f in range(int(s['start']*FPS), min(NF,int(math.ceil(s['end']*FPS)))):
        spk[f]=s['speaker']

# ---------- photo slots ----------
SLOTS=[(0.6,8.2,'OS OITO ANOS SEM MIM','fotos 2008 – 2016'),
       (8.8,13.6,'A CRIATURA PEQUENA, SEM PELO','fotos de bebé'),
       (19.2,24.6,'LEVARAM-NA AO MÉDICO','a Boo aos 7 anos'),
       (28.4,38.0,'E REPETIU TUDO À FARMACÊUTICA','farmácia — ilustração'),
       (38.4,41.8,'ZERO GRAMAS DE COMIDA','tigela vazia — ilustração')]
fb=ImageFont.truetype(FB,40); fm=ImageFont.truetype(FM,26); fl=ImageFont.truetype(FL,28)
ftitle=ImageFont.truetype(FB,34); fsub=ImageFont.truetype(FL,24)

def draw_slot(canvas, t, s):
    a,b,title,sub = s
    if not (a-0.4 <= t <= b+0.4): return
    fade=min(1.0,(t-(a-0.4))/0.5, ((b+0.4)-t)/0.5)
    fade=max(0.0,min(1.0,fade))
    sw,sh=660,352
    lay=Image.new('RGBA',(sw+60,sh+70),(0,0,0,0))
    d=ImageDraw.Draw(lay)
    d.rounded_rectangle([30,34,30+sw,34+sh], 10, fill=(238,228,206,255), outline=(120,98,66,255), width=5)
    d.rounded_rectangle([54,58,6+sw,10+sh], 6, outline=(176,150,110,255), width=2)
    for yy in range(70, sh+10, 28):
        d.line([(78,yy),(sw-18,yy)], fill=(206,192,166,255), width=1)
    d.text((30+sw/2, 30+sh/2-26), title, font=ftitle, fill=(104,84,56,255), anchor='mm')
    d.text((30+sw/2, 30+sh/2+22), sub, font=fsub, fill=(142,122,92,255), anchor='mm')
    d.text((30+sw/2, 16), 'foto a entrar aqui', font=fm, fill=(168,150,120,255), anchor='mm')
    lay=lay.rotate(-1.4, resample=Image.BICUBIC, expand=False)
    al=np.array(lay); al[...,3]=(al[...,3]*fade).astype(np.uint8)
    lay=Image.fromarray(al)
    sc=0.94+0.06*fade
    lay=lay.resize((int(lay.width*sc),int(lay.height*sc)), Image.LANCZOS)
    canvas.alpha_composite(lay, (int(W/2-lay.width/2), int(54)))

fword=ImageFont.truetype(FB,132); fwsub=ImageFont.truetype(FL,32)
def draw_word_card(canvas, t):
    a,b = 24.9, 26.9
    if not (a-0.35 <= t <= b+0.45): return
    fade=max(0.0,min(1.0,min((t-(a-0.35))/0.3, ((b+0.45)-t)/0.45)))
    lay=Image.new('RGBA',(W,H),(8,20,22,int(205*fade)))
    d=ImageDraw.Draw(lay)
    push=int(14*(1-min(1.0,(t-a+0.35)/0.45)))
    d.text((W/2, H/2-18+push),'ENDOCARDITE', font=fword, fill=(236,214,160,int(255*fade)), anchor='mm')
    d.text((W/2, H/2+72+push),'disse ela, com sete anos, ao médico', font=fwsub, fill=(198,184,160,int(230*fade)), anchor='mm')
    d.line([(W/2-250,H/2+34+push),(W/2+250,H/2+34+push)], fill=(226,186,96,int(190*fade)), width=3)
    canvas.alpha_composite(lay,(0,0))

def draw_lower_third(canvas, t):
    if t>4.2: return
    fade=min(1.0, t/0.6, (4.2-t)/0.7); fade=max(0.0,min(1.0,fade))
    lay=Image.new('RGBA',(900,150),(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.line([(0,8),(78,8)], fill=(226,186,96,255), width=5)
    d.text((0,34),'ATO 1', font=fb, fill=(226,186,96,255))
    d.text((0,96),'Os anos que não contam', font=fl, fill=(232,222,206,255))
    al=np.array(lay); al[...,3]=(al[...,3]*fade).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(al),(112,66))

def shadow(canvas, cx, by, rw, alpha):
    w=int(rw*2.0); h=70; m=46
    lay=Image.new('RGBA',(w+2*m, h+2*m),(0,0,0,0))
    ImageDraw.Draw(lay).ellipse([m,m,m+w,m+h], fill=(0,0,0,int(135*alpha)))
    lay=lay.filter(ImageFilter.GaussianBlur(22))
    canvas.alpha_composite(lay,(int(cx-lay.width/2), int(by-h/2-m+6)))

LX, TX, BASE = 600, 1352, 1004
proc=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),
                       '-i','-','-an','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',
                       'Ato1_montagem_SEM_SOM.mp4'], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
for f in range(NF):
    t=f/FPS
    canvas=BG.copy().convert('RGBA')
    e=env[f]
    for name,X,poses,cur in (('lazyj',LX,pose,pose[f]),('tsuki',TX,pose_t,pose_t[f])):
        talking = (spk[f]==name)
        bright = 1.0 if talking else 0.72
        scale = (1.0 + 0.045*e) if talking else 0.93
        im=sprite(name,cur,bright,scale)
        bob = int(-7*e) if talking else int(2*math.sin(t*1.5+ (0 if name=='lazyj' else 2)))
        sway = int(3*math.sin(t*0.9 + (0 if name=='lazyj' else 1.7)))
        shadow(canvas, X+sway, BASE, im.width*0.42, 0.85 if talking else 0.5)
        canvas.alpha_composite(im, (int(X-im.width/2+sway), int(BASE-im.height+bob)))
    for s in SLOTS: draw_slot(canvas,t,s)
    draw_word_card(canvas,t)
    draw_lower_third(canvas,t)
    proc.stdin.write(canvas.convert('RGB').tobytes())
    if f%150==0: print(f'{f}/{NF}', flush=True)
proc.stdin.close(); proc.wait()
print('feito')
