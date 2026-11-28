#!/usr/bin/env python3
"""Cuts the launcher's living-art layers (assets/fx) out of the v2.00 background picture.

Usage: python tools/make_launcher_fx.py   (run where background.png is; writes ./fx/)
Needs numpy, opencv-python and Pillow. Every layer is the artist's own picture: masks of
the rotor blades, the three spirits, the lit windows and the GEIST letters, and the sky and
mist behind the blades and spirits filled in from their surroundings (cv2.inpaint), so the
launcher can spin, float and light them. Positions are written to fx/layers.txt.
"""
import os
os.makedirs('fx', exist_ok=True)

# ---- rotor blades
import numpy as np, cv2
from PIL import Image
im=np.asarray(Image.open('background.png').convert('RGB')).astype(np.float32)
H,W,_=im.shape
lum=im.mean(axis=2); bgb=cv2.GaussianBlur(lum,(0,0),9); dark=bgb-lum
yy,xx=np.mgrid[0:H,0:W]
def seg(p,q,w):
    p=np.array(p,float);q=np.array(q,float);d=q-p;L=(d**2).sum()
    t=np.clip(((xx-p[0])*d[0]+(yy-p[1])*d[1])/L,0,1)
    return np.hypot(xx-(p[0]+t*d[0]),yy-(p[1]+t*d[1]))<w
segs=[((1485,99),(1376,58),9),((1490,99),(1553,60),9),((1503,108),(1602,131),8),
      ((1412,177),(1356,166),5),((1418,176),(1437,162),5),((1425,180),(1470,188),4)]
band=np.zeros((H,W),bool)
for p,q,w in segs: band|=seg(p,q,w)
m=band&(dark>2)
m=cv2.dilate(m.astype(np.uint8),np.ones((5,5),np.uint8),1)
vis=im.copy(); vis[m>0]=[255,0,255]
pass #[30:230,1340:1672].astype(np.uint8)).resize((664,400)).save('rotor_vis.png')
out=cv2.inpaint(im.astype(np.uint8)[:,:,::-1],m,7,cv2.INPAINT_TELEA)[:,:,::-1]
pass #[30:230,1340:1672]).resize((664,400)).save('rotor_inp.png')
np.save('rotor_mask.npy',m)

# ---- spirits
import numpy as np, cv2
from PIL import Image
im=np.asarray(Image.open('background.png').convert('RGB')).astype(np.float32)
H,W,_=im.shape
yy,xx=np.mgrid[0:H,0:W]
sp={'L':((1432,512,14,18),[(1406,529),(1458,529),(1476,548),(1482,600),(1470,642),(1396,642),(1384,600),(1388,548)]),
    'M':((1505,497,16,20),[(1476,516),(1534,516),(1558,538),(1564,600),(1552,648),(1460,648),(1448,600),(1452,538)]),
    'R':((1582,507,14,18),[(1558,524),(1606,524),(1624,545),(1630,600),(1620,642),(1548,642),(1538,600),(1542,545)])}
masks={}
for k,((cx,cy,rx,ry),poly) in sp.items():
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1)
    m[((xx-cx)/rx)**2+((yy-cy)/ry)**2<1]=1
    m=cv2.GaussianBlur(m.astype(np.float32),(0,0),3.0)
    fade=np.clip((650-yy)/45.0,0,1); m*=fade
    masks[k]=m
np.save('sp_masks.npy',np.stack([masks['L'],masks['M'],masks['R']]))
u=np.maximum.reduce(list(masks.values()))
vis=im.copy(); vis=vis*(1-u[...,None]*0.6)+np.array([0,255,0])*u[...,None]*0.6
pass #[470:660,1370:1660].astype(np.uint8)).resize((580,380)).save('sp_vis2.png')

# ---- layers
import numpy as np, cv2, json
from PIL import Image
src=np.asarray(Image.open('background.png').convert('RGB')).astype(np.float32)
H,W,_=src.shape
R,G,B=src[...,0],src[...,1],src[...,2]
yy,xx=np.mgrid[0:H,0:W]
man={}
def save_rgba(name,rgb,alpha,box):
    x0,y0,x1,y1=box
    a=np.clip(alpha[y0:y1,x0:x1],0,1)
    img=np.dstack([np.clip(rgb[y0:y1,x0:x1],0,255),a*255]).astype(np.uint8)
    Image.fromarray(img,'RGBA').save('fx/'+name+'.png')
    man[name]=[x0,y0,x1,y1]
# 1 title letters (white, alpha = letter brightness)
lum=(R+G+B)/3
reg=(xx>=104)&(xx<600)&(yy>=104)&(yy<216)&~((xx>572)&(yy<138))
t=np.clip((lum-110)/100,0,1)*reg
t=cv2.GaussianBlur(t.astype(np.float32),(0,0),0.8)
save_rgba('title',np.full_like(src,255),t,(100,100,604,220))
# 2 window lights (warm + the dome light)
reg=(xx>1415)&(xx<1665)&(yy>290)&(yy<395)
win=reg&(((R>120)&(G>95)&(B<R*0.85))|((lum>150)&(yy<330)&(xx<1480)))
w=cv2.GaussianBlur(cv2.dilate(win.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.2)
save_rgba('windows',np.zeros_like(src),w,(1410,285,1670,400))
# 3 rotor patch: the sky with the painted blades taken out
m=np.load('rotor_mask.npy')
inp=cv2.inpaint(src.astype(np.uint8)[:,:,::-1],m,7,cv2.INPAINT_TELEA)[:,:,::-1].astype(np.float32)
a=cv2.GaussianBlur(cv2.dilate(m,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2)
a=np.clip(a*1.5,0,1)
save_rgba('rotor_patch',inp,a,(1340,40,1620,200))
# 4 spirits: patch behind, then each spirit as a sprite
sm=np.load('sp_masks.npy')
u=np.maximum.reduce(list(sm))
um=(cv2.dilate((u>0.02).astype(np.uint8),np.ones((11,11),np.uint8)))
inp=cv2.inpaint(src.astype(np.uint8)[:,:,::-1],um,9,cv2.INPAINT_TELEA)[:,:,::-1].astype(np.float32)
inp=cv2.GaussianBlur(inp,(0,0),2.5)
pa=cv2.GaussianBlur(um.astype(np.float32),(0,0),3)*np.clip((660-yy)/40.0,0,1)
save_rgba('spirit_patch',inp,pa,(1370,470,1650,670))
for i,k in enumerate('LMR'):
    ys,xs=np.where(sm[i]>0.01); box=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
    save_rgba('spirit_'+k,src,sm[i],box)
json.dump({k:[int(v) for v in b] for k,b in man.items()},open('fx/boxes.json','w'),indent=0)
print(man)
# 5 smoke puffs: fractal noise, soft-edged
rng=np.random.default_rng(7)
def fbm(n):
    acc=np.zeros((n,n),np.float32)
    for o,amp in [(4,1),(8,.5),(16,.25),(32,.12)]:
        g=rng.random((o,o)).astype(np.float32); acc+=amp*cv2.resize(g,(n,n),interpolation=cv2.INTER_CUBIC)
    return (acc-acc.min())/(acc.max()-acc.min())
for i in range(3):
    n=256; f=fbm(n); r=np.hypot(*np.mgrid[-1:1:n*1j,-1:1:n*1j])
    a=np.clip(f*1.6-0.55,0,1)*np.clip(1-r,0,1)**1.5
    a=cv2.GaussianBlur(a,(0,0),3)
    img=np.dstack([np.full((n,n),255),np.full((n,n),255),np.full((n,n),255),np.clip(a/a.max(),0,1)*255]).astype(np.uint8)
    Image.fromarray(img,'RGBA').save(f'fx/smoke{i}.png')

with open('fx/layers.txt','w') as f:
    for k,v in man.items(): f.write(f"{k} {int(v[0])} {int(v[1])}\n")
    for i in range(3): f.write(f"smoke{i} 0 0\n")
import numpy as np, cv2
from PIL import Image
im=np.asarray(Image.open('background.png').convert('RGB')).astype(np.float32)
H,W,_=im.shape; R,G,B=im[...,0],im[...,1],im[...,2]
yy,xx=np.mgrid[0:H,0:W]
john=np.zeros((H,W),np.uint8)
poly=[(850,190),(900,170),(990,172),(1025,205),(1032,260),(1022,310),(1002,333),(1080,320),(1094,345),(1097,400),(1120,420),(1165,410),(1188,395),(1203,340),(1222,316),(1290,298),(1322,355),(1306,382),(1297,440),(1292,620),(790,620),(790,190)]
cv2.fillPoly(john,[np.array(poly,np.int32)],1)
ja=cv2.GaussianBlur(john.astype(np.float32),(0,0),1.5)
# painted orbit arcs and orbs: orange-red light in the sky around the ghost
reg=(xx>880)&(xx<1445)&(yy>25)&(yy<370)&(john==0)
core=((xx-1133)/85.0)**2+((yy-250)/62.0)**2<1
arc=reg&~core&(((R>85)&(R-B>22)&(R>G))|((R>190)&(R>=B)))
near=cv2.dilate(arc.astype(np.uint8),np.ones((5,5),np.uint8),5)>0
arc=arc|(near&reg&~core&(R>45)&((R-B>4)|(R-G>14)))
arc=cv2.dilate(arc.astype(np.uint8),np.ones((5,5),np.uint8),2)
arc[john>0]=0
inp=cv2.inpaint(im.astype(np.uint8)[:,:,::-1],arc,6,cv2.INPAINT_TELEA)[:,:,::-1].astype(np.float32)
wide=(cv2.dilate(arc,np.ones((5,5),np.uint8),8)>0)&reg&~core
fix=inp.copy(); cap=fix[...,1]*1.05+4
fix[...,0]=np.where(wide,np.minimum(fix[...,0],cap),fix[...,0]); inp=fix
aa=np.clip(cv2.GaussianBlur(np.maximum(arc,wide.astype(np.uint8)).astype(np.float32),(0,0),3)*1.4,0,1)
def save(name,rgb,a,box):
    x0,y0,x1,y1=box
    Image.fromarray(np.dstack([rgb[y0:y1,x0:x1],a[y0:y1,x0:x1]*255]).astype(np.uint8),'RGBA').save('fx/'+name+'.png')
save('orbit_patch',inp,aa,(870,20,1450,380))
save('john',im,ja,(790,165,1330,620))
v=inp*(1-aa[...,None])+im*0; v=im*(1-aa[...,None])+inp*aa[...,None]
Image.fromarray(v[20:400,850:1460].astype(np.uint8)).save('arc_vis.png')
with open("fx/layers.txt","a") as f: f.write("orbit_patch 870 20\njohn 790 165\n")
import numpy as np, cv2
from PIL import Image
im=np.asarray(Image.open('background.png').convert('RGB')).astype(np.float32)
H,W,_=im.shape; R,G,B=im[...,0],im[...,1],im[...,2]
# where the blue energy and smoke are: bright, strongly blue
e=np.clip((B-R-40)/80,0,1)*np.clip((B-70)/90,0,1)
e=cv2.GaussianBlur(e,(0,0),14); e/=max(e.max(),1e-6); e=np.clip(e*1.8,0,1)
keep=np.ones((H,W),np.uint8)
polys=[[(850,190),(900,170),(990,172),(1025,205),(1032,260),(1022,310),(1002,333),(1080,320),(1094,345),(1097,400),(1120,420),(1165,410),(1188,395),(1203,340),(1222,316),(1290,298),(1322,355),(1306,382),(1297,440),(1292,941),(640,941),(700,420),(790,190)],
       [(0,0),(700,0),(700,320),(470,330),(470,780),(0,780)],        # title, Volks's lower face, menu
       [(0,860),(1672,860),(1672,941),(0,941)],                      # status bar
       [(1340,40),(1672,40),(1672,420),(1340,420)],                  # helicopters, observatory
       [(1370,470),(1650,470),(1650,660),(1370,660)],                # the red spirits
       [(380,380),(640,380),(640,760),(380,760)],                    # soldiers
       [(1060,40),(1200,40),(1200,150),(1060,150)]]                  # the ghost's face
for p in polys: cv2.fillPoly(keep,[np.array(p,np.int32)],0)
k=cv2.GaussianBlur(keep.astype(np.float32),(0,0),10)
w=e*k
step=12; nx,ny=W//step+1,H//step+1
g=cv2.resize(w,(nx,ny),interpolation=cv2.INTER_AREA)
Image.fromarray((np.clip(g,0,1)*255).astype(np.uint8)).save('fx/flow.png')
Image.fromarray((np.clip(w,0,1)*255).astype(np.uint8)).resize((836,470)).save('flow_vis.png')
print(nx,ny)
