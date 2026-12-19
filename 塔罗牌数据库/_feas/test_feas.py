# -*- coding: utf-8 -*-
import os, glob, time, random, math, json
import numpy as np, cv2
def imread(path, flag=cv2.IMREAD_COLOR):
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), flag)

BASE = r'D:/塔罗牌/塔罗牌数据库'
files = sorted(glob.glob(os.path.join(BASE, 'card_images', '*.jpg')))
ids = [os.path.basename(f).split('_',1)[1][:-4] for f in files]
print('templates', len(files))

sift = cv2.SIFT_create(nfeatures=400)

def feats(gray):
    kp, des = sift.detectAndCompute(gray, None)
    pts = np.float32([k.pt for k in kp]) if kp else np.zeros((0,2), np.float32)
    return pts, des

t0 = time.time()
T = []
for f, cid in zip(files, ids):
    g = imread(f, cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    pts, des = feats(g)
    T.append({'id': cid, 'pts': pts, 'des': des, 'h': g.shape[0], 'w': g.shape[1]})
print('build time %.1fs' % (time.time()-t0), 'avg kp', np.mean([len(t['pts']) for t in T]).round(1))

bf = cv2.BFMatcher(cv2.NORM_L2)

def synthesize(img):
    h, w = img.shape[:2]
    canvas = np.full((1000, 800, 3), (235, 235, 235), np.uint8)
    ang = random.uniform(-18, 18)
    scale = random.uniform(0.75, 1.15)
    persp = random.uniform(-0.08, 0.08)
    m = cv2.getRotationMatrix2D((w/2, h/2), ang, scale)
    cx, cy = 400 + random.randint(-40, 40), 500 + random.randint(-40, 40)
    m[0,2] += cx - w/2; m[1,2] += cy - h/2
    src = np.float32([[0,0],[w,0],[w,h],[0,h]])
    dst = cv2.transform(src[None], m)[0]
    dst[0] += [persp*w, random.uniform(-0.05,0.05)*h/2]; dst[2] += [random.uniform(-0.05,0.05)*w, random.uniform(-0.05,0.05)*h/2]
    H = cv2.getPerspectiveTransform(src, dst.astype(np.float32))
    # 随机纸面底色
    bg = np.full((1000, 800, 3), (random.randint(120,250),)*3, np.uint8)
    warp = cv2.warpPerspective(img, H, (800, 1000), borderValue=(0,0,0))
    mask = cv2.warpPerspective(np.full((h,w), 255, np.uint8), H, (800, 1000))
    out = bg.copy(); out[mask>0] = warp[mask>0]
    # 光照/噪声/模糊
    alpha = random.uniform(0.75, 1.25); beta = random.uniform(-30, 30)
    out = np.clip(out.astype(np.float32)*alpha + beta, 0, 255).astype(np.uint8)
    if random.random() < 0.6:
        out = cv2.GaussianBlur(out, (3,3), 0)
    noise = np.random.default_rng(0).normal(0, random.uniform(2, 8), out.shape).astype(np.int16)
    out = np.clip(out.astype(np.int16)+noise, 0, 255).astype(np.uint8)
    return out

def match_query(qgray, topk=6):
    qpts, qdes = feats(qgray)
    if qdes is None or len(qdes) < 8: return []
    scored = []
    for t in T:
        knn = bf.knnMatch(qdes, t['des'], k=2)
        good = [m for m, n in knn if m.distance < 0.75*n.distance]
        scored.append((len(good), t, good))
    scored.sort(key=lambda x: -x[0])
    res = []
    for ng, t, good in scored[:topk]:
        if ng < 6: continue
        src = qpts[[m.queryIdx for m in good]]
        dst = t['pts'][[m.trainIdx for m in good]]
        H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
        inl = int(inl.sum()) if inl is not None else 0
        res.append((inl, t['id'], ng))
    res.sort(key=lambda x: -x[0])
    return res

random.seed(7)
N = 40
ok1 = ok2 = 0; times = []; margins = []
for i in range(N):
    img = imread(files[i], cv2.IMREAD_COLOR)
    q = synthesize(img)
    g = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY)
    t1 = time.time(); res = match_query(g); times.append(time.time()-t1)
    true_id = ids[i]
    rank = next((j for j, r in enumerate(res) if r[1]==true_id), None)
    top1 = res[0][1] if res else None
    if top1 == true_id: ok1 += 1
    elif rank is not None and rank < 3: ok2 += 1
    if top1 == true_id and len(res) > 1:
        margins.append(res[0][0] / max(1, res[1][0]))
    if i < 6 or top1 != true_id:
        print(f"{i:02d} {true_id:16} -> {[(r[2], r[0]) for r in res[:3]]} {'OK' if top1==true_id else 'XX'}")
print('top1 %d/%d  top3 %d/%d' % (ok1, N, ok1+ok2, N))
print('avg time %.2fs  max %.2fs' % (np.mean(times), max(times)))
if margins: print('top1/inlier margin median %.2f min %.2f' % (np.median(margins), min(margins)))
