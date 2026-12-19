# -*- coding: utf-8 -*-
import os, glob, time, random
import numpy as np, cv2
def imread(path, flag=cv2.IMREAD_COLOR):
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), flag)
BASE = r'D:/塔罗牌/塔罗牌数据库'
files = sorted(glob.glob(os.path.join(BASE, 'card_images', '*.jpg')))
ids = [os.path.basename(f).split('_',1)[1][:-4] for f in files]
sift = cv2.SIFT_create(nfeatures=600)
def feats(gray):
    kp, des = sift.detectAndCompute(gray, None)
    return (np.float32([k.pt for k in kp]) if kp else np.zeros((0,2),np.float32)), des
T=[]
for f,cid in zip(files,ids):
    g=imread(f,cv2.IMREAD_GRAYSCALE); g=cv2.resize(g,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    p,d=feats(g); T.append({'id':cid,'pts':p,'des':d})
bf=cv2.BFMatcher(cv2.NORM_L2)
def match(qgray, topk=6):
    qp,qd=feats(qgray)
    if qd is None or len(qd)<8: return []
    sc=[]
    for t in T:
        knn=bf.knnMatch(qd,t['des'],k=2)
        good=[m for m,n in knn if m.distance<0.78*n.distance]
        sc.append((len(good),t,good))
    sc.sort(key=lambda x:-x[0]); out=[]
    for ng,t,good in sc[:topk]:
        if ng<5: continue
        src=qp[[m.queryIdx for m in good]]; dst=t['pts'][[m.trainIdx for m in good]]
        H,inl=cv2.findHomography(src,dst,cv2.RANSAC,4.0)
        out.append((int(inl.sum()) if inl is not None else 0, t['id'], ng))
    out.sort(key=lambda x:-x[0]); return out

def render(img, card_w=260, ang=0, persp=0.0, blur=0, noise=0, glare=0, occl=0, jpeg=90, canvas=(900,1300)):
    h,w=img.shape[:2]; W,H=canvas
    sc=card_w/w; src=np.float32([[0,0],[w,0],[w,h],[0,h]])
    m=cv2.getRotationMatrix2D((w/2,h/2),ang,sc)
    pts=cv2.transform(src[None],m)[0]
    if persp:
        pts[0]+=persp*w*sc; pts[2]+=[persp*w*sc*0.5, -persp*h*sc*0.3]
    cx,cy=W/2+random.randint(-80,80), H/2+random.randint(-100,100)
    pts+= [cx-w*sc/2, cy-h*sc/2]
    Hm=cv2.getPerspectiveTransform(src,pts.astype(np.float32))
    bg=np.full((H,W,3),235,np.uint8)
    warp=cv2.warpPerspective(img,Hm,(W,H)); mask=cv2.warpPerspective(np.full((h,w),255,np.uint8),Hm,(W,H))
    out=bg.copy(); out[mask>0]=warp[mask>0]
    if occl:  # 用背景色块遮住一角/一边
        x0=int(pts[:,0].min()); x1=int(pts[:,0].max()); y0=int(pts[:,1].min()); y1=int(pts[:,1].max())
        k=occl
        out[y0:y1, x0:x0+int((x1-x0)*k)] = 200
    if glare:  # 白色反光斑
        ov=out.astype(np.float32); yy,xx=np.mgrid[0:H,0:W]
        cxg=random.randint(W//3,2*W//3); cyg=random.randint(H//3,2*H//3)
        g=np.exp(-(((xx-cxg)**2+(yy-cyg)**2)/(2*90.0**2)))*glare
        out=np.clip(ov*(1-g[...,None])+255*g[...,None],0,255).astype(np.uint8)
    if blur: out=cv2.GaussianBlur(out,(0,0),blur)
    if noise: out=np.clip(out.astype(np.int16)+np.random.default_rng(1).normal(0,noise,out.shape).astype(np.int16),0,255).astype(np.uint8)
    ok,enc=cv2.imencode('.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,jpeg]); out=cv2.imdecode(enc,1)
    return out

cases = {
 '普通拍照(斜8°+透视+压缩)': dict(card_w=260, ang=8, persp=0.06, blur=0.6, noise=5, jpeg=70),
 '远拍小牌(宽110px)':        dict(card_w=110, ang=5, blur=0.5, noise=4, jpeg=70),
 '大角度(±35°)':             dict(card_w=240, ang=35, persp=0.08, blur=0.6, noise=5, jpeg=70),
 '强反光(glare 0.8)':        dict(card_w=250, ang=5, glare=0.8, noise=4, jpeg=70),
 '遮挡1/3边':                dict(card_w=260, ang=5, occl=0.33, noise=4, jpeg=70),
 '模糊(σ=2.0)+暗光':         dict(card_w=250, ang=5, blur=2.0, noise=6, jpeg=60),
 '低质截图(宽150 q40)':      dict(card_w=150, ang=0, noise=2, jpeg=40),
}
random.seed(11)
for name, kw in cases.items():
    ok=0; N=30; t0=time.time(); bad=[]; scores=[]
    for i in range(N):
        idx=random.randrange(len(files))
        img=imread(files[idx]); q=render(img, **kw)
        res=match(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY))
        top=res[0] if res else (0,'-',0)
        if top[1]==ids[idx]: ok+=1; scores.append(top[0])
        else: bad.append((ids[idx], top[1], top[0]))
    print(f"{name:26} {ok}/{N}  平均内点{np.mean(scores) if scores else 0:5.1f}  {(time.time()-t0)/N:.2f}s/张  失败例:{bad[:3]}")
