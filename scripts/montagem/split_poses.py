from PIL import Image
import numpy as np, os, json

os.makedirs('assets/poses', exist_ok=True)
out = {}
for name in ['lazyj','tsuki']:
    im = Image.open(f'assets/{name}.png').convert('RGBA')
    a = np.array(im)
    rgb = a[...,:3].astype(np.int16); alpha = a[...,3]
    # ink = not white and not transparent
    nonwhite = ((255-rgb).max(axis=2) > 28) & (alpha > 40)
    colmass = nonwhite.sum(axis=0)
    occupied = colmass > 2
    # find runs of occupied columns
    runs=[]; s=None
    for i,v in enumerate(occupied):
        if v and s is None: s=i
        if not v and s is not None:
            runs.append((s,i)); s=None
    if s is not None: runs.append((s,len(occupied)))
    # merge runs separated by small gaps
    merged=[]
    for r in runs:
        if merged and r[0]-merged[-1][1] < 12: merged[-1]=(merged[-1][0], r[1])
        else: merged.append(r)
    merged=[r for r in merged if r[1]-r[0] > 60]
    print(name, 'poses encontradas:', len(merged), [ (b-a_) for a_,b in merged])
    paths=[]
    for i,(x0,x1) in enumerate(merged):
        sub = nonwhite[:, x0:x1]
        rows = np.where(sub.sum(axis=1) > 1)[0]
        y0,y1 = rows.min(), rows.max()+1
        crop = a[y0:y1, x0:x1].copy()
        # white -> transparent, soft
        c_rgb = crop[...,:3].astype(np.int16)
        whiteness = (255 - (255-c_rgb).max(axis=2)).astype(np.float32)/255.0
        newalpha = np.clip((1.0-whiteness)*1.9, 0, 1) * (crop[...,3]/255.0)
        crop[...,3] = (newalpha*255).astype(np.uint8)
        p=f'assets/poses/{name}_{i}.png'
        Image.fromarray(crop).save(p)
        paths.append({'path':p,'w':int(x1-x0),'h':int(y1-y0)})
    out[name]=paths
json.dump(out, open('assets/poses/index.json','w'), indent=1)
