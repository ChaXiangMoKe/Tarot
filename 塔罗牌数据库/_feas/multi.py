# -*- coding: utf-8 -*-
"""一张照片里多张牌：逐模板匹配 + 单应性定位 + 去重"""
import os, glob, random, time
import numpy as np, cv2
def imread(p, flag=cv2.IMREAD_COLOR):
    return cv2.imdecode(np.fromfile(p, dtype=np.uint8), flag)
BASE = r'D:/塔罗牌/塔罗牌数据库'
files = sorted(glob.glob(os.path.join(BASE, 'card_images', '*.jpg')))
ids = [os.path.basename(f).split('_',1)[1][:-4] for f in files]
sift = cv2.SIFT_create(nfeatures=0, contrastThreshold=0.03)
def feats(g):
    kp, des = sift.detectAndCompute(g, None)
    return (np.float32([k.pt for k in kp]) if kp else np.zeros((0,2),np.float32)), des
T=[]
for f,cid in zip(files,ids):
    g=imread(f,cv2.IMREAD_GRAYSCALE)
    if 'wands_knight' in cid:   # 双图不对齐，多牌场景也按左图裁一份更稳（这里先用整张）
        pass
    g=cv2.resize(g,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    p,d=feats(g); T.append({'id':cid,'pts':p,'des':d,'wh':(g.shape[1],g.shape[0])})
bf=cv2.BFMatcher(cv2.NORM_L2)

def find_cards(qgray):
    qp,qd=feats(qgray)
    if qd is None or len(qd)<10: return []
    cands=[]
    for t in T:
        knn=bf.knnMatch(qd,t['des'],k=2)
        good=[m for m,n in knn if m.distance<0.78*n.distance]
        if len(good)<10: continue
        src=qp[[m.queryIdx for m in good]]; dst=t['pts'][[m.trainIdx for m in good]]
        H,inl=cv2.findHomography(dst,src,cv2.RANSAC,5.0)   # 模板坐标 -> 查询图坐标
        if H is None: continue
        n=int(inl.sum())
        if n<20: continue
        w,h=t['wh']
        quad=cv2.perspectiveTransform(np.float32([[[0,0]],[[w,0]],[[w,h]],[[0,h]]]),H).reshape(-1,2)
        # 形状合理性：两条邻边长度、夹角
        e1=quad[1]-quad[0]; e2=quad[3]-quad[0]
        l1=np.linalg.norm(e1); l2=np.linalg.norm(e2)
        if l1<40 or l2<40: continue
        ratio=(l1/l2)/(w/h)
        if not (0.55<ratio<1.8): continue
        cosang=abs(float(e1@e2)/(l1*l2))
        if cosang>0.35: continue
        cands.append({'id':t['id'],'inl':n,'quad':quad})
    cands.sort(key=lambda c:-c['inl'])
    chosen=[]
    def overlaps(a,b):
        # 两个凸四边形中心距小于对角线和的一半 → 视为重叠
        ca=a.mean(0); cb=b.mean(0)
        ra=np.linalg.norm(a-ca,axis=1).max(); rb=np.linalg.norm(b-cb,axis=1).max()
        return np.linalg.norm(ca-cb) < 0.7*(ra+rb)
    for c in cands:
        if any(overlaps(c['quad'],o['quad']) for o in chosen): continue
        chosen.append(c)
    return chosen

def make_scene(k, W=1400, H=1000, card_w=(190,240)):
    random.seed()
    bg = np.full((H,W,3), (150,170,185), np.uint8)
    bg = np.clip(bg.astype(np.int16)+np.random.default_rng(0).normal(0,10,bg.shape).astype(np.int16),0,255).astype(np.uint8)
    idxs=random.sample(range(len(files)), k)
    slots=[(W*0.28,H*0.3),(W*0.72,H*0.3),(W*0.28,H*0.74),(W*0.72,H*0.74)]
    for n,i in enumerate(idxs):
        img=imread(files[i]); h,w=img.shape[:2]
        cw=random.randint(*card_w); sc=cw/w
        ang=random.uniform(-25,25)
        m=cv2.getRotationMatrix2D((w/2,h/2),ang,sc)
        cx,cy=slots[n]; cx+=random.randint(-60,60); cy+=random.randint(-50,50)
        m[0,2]+=cx-w/2; m[1,2]+=cy-h/2
        warped=cv2.warpAffine(img,m,(W,H)); mask=cv2.warpAffine(np.full((h,w),255,np.uint8),m,(W,H))
        bg[mask>0]=warped[mask>0]
    bg=np.clip(bg.astype(np.float32)*random.uniform(.85,1.05)+random.uniform(-10,10),0,255).astype(np.uint8)
    ok,enc=cv2.imencode('.jpg',bg,[cv2.IMWRITE_JPEG_QUALITY,80]); bg=cv2.imdecode(enc,1)
    return bg, [ids[i] for i in idxs]

for k in (2,3,4):
    ok=0; N=10; t0=time.time(); miss=[]; false=[]
    for _ in range(N):
        scene, truth=make_scene(k)
        res=find_cards(cv2.cvtColor(scene,cv2.COLOR_BGR2GRAY))
        got=[r['id'] for r in res]
        hit=len(set(got)&set(truth))
        ok+=hit
        if set(truth)-set(got): miss.append((truth,[ (r['id'],r['inl']) for r in res]))
        if set(got)-set(truth): false.append((truth,[(r['id'],r['inl']) for r in res]))
    print(f"{k} 张/张照片: 召回 {ok}/{N*k} ({ok/(N*k)*100:.0f}%)  误识 {len(false)} 次  {(time.time()-t0)/N:.2f}s/张")
    for m in miss[:2]: print('  漏:',m)
    for f in false[:2]: print('  误:',f)
