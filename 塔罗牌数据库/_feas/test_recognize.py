# -*- coding: utf-8 -*-
"""recognize_photo.py 的合成场景回归测试：1–3 张牌 + 旋转/缩放/噪声/透视"""
import os, sys, random, time, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import recognize_photo as R

random.seed(20261218)
templates, _ = R.build_templates()
sift_q = cv2.SIFT_create(nfeatures=2000, contrastThreshold=0.03)
ids = sorted(set(t["id"] for t in templates))
print("template count", len(templates), "card ids", len(ids))
for t in templates:
    if t["id"] == "wands_knight":
        print("  wands_knight part", t["part"], "wh", t["wh"])

# 牌面素材：每张牌的第一个模板（权杖骑士用它自己的每幅图分别作为牌面素材）
faces = {}
for t in templates:
    if t["id"] not in faces:
        parts = [x for x in templates if x["id"] == t["id"]]
        faces[t["id"]] = parts
# 为了合成，重新读原始 jpg（裁切后的图）
def face_img(cid, part=0):
    f = None
    for x in sorted(os.listdir(R.CARDS_DIR)):
        if x.endswith(".jpg") and x.split("_", 1)[1][:-4] == cid:
            f = os.path.join(R.CARDS_DIR, x); break
    img = R.imread_bgr(f)
    return img

mats = []
for cid in ids:
    img = face_img(cid)
    h, w = img.shape[:2]
    if w / h > 1.1:
        parts, _ = R.split_wide(img)
        for p in parts:
            mats.append((cid, p))
    else:
        mats.append((cid, img))
print("synthetic source faces", len(mats))

def render(img, cw, ang, persp, blur=0.5, noise=4, jpeg=75, W=1200, H=900, cx=600, cy=450):
    h, w = img.shape[:2]
    sc = cw / w
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    m = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
    pts = cv2.transform(src[None], m)[0]
    if persp:
        pts[0] += [persp * w * sc, 0]
        pts[2] -= [persp * w * sc * 0.7, 0]
        pts[1] += [0, persp * h * sc * 0.5]
    pts += [cx - w * sc / 2, cy - h * sc / 2]
    Hm = cv2.getPerspectiveTransform(src, pts.astype(np.float32))
    bg = np.full((H, W, 3), (150, 170, 185), np.uint8)
    warp = cv2.warpPerspective(img, Hm, (W, H))
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), Hm, (W, H))
    out = bg.copy(); out[mask > 0] = warp[mask > 0]
    if blur:
        out = cv2.GaussianBlur(out, (0, 0), blur)
    if noise:
        out = np.clip(out.astype(np.int16) + np.random.default_rng(rand_seed[0]).normal(0, noise, out.shape).astype(np.int16), 0, 255).astype(np.uint8)
    ok, enc = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, jpeg])
    return cv2.imdecode(enc, 1)

rand_seed = [1]
for k in (1, 2, 3):
    ok = 0; N = 15; tot = 0; wrong = []; t_all = 0
    for trial in range(N):
        rand_seed[0] += 1
        random.seed(1000 + k * 100 + trial)
        picks = random.sample(mats, k)
        W, H = 1200, 900
        slots = [(350, 300), (850, 300), (600, 650)] if k == 3 else [(400, 450), (800, 450)]
        bg = np.full((H, W, 3), (150, 170, 185), np.uint8)
        truth = []
        for n, (cid, img) in enumerate(picks):
            h, w = img.shape[:2]
            cw = random.randint(160, 230); sc = cw / w
            ang = random.uniform(-25, 25)
            if random.random() < 0.15: ang += 180  # 偶尔倒放
            m = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
            cx, cy = slots[n]; cx += random.randint(-50, 50); cy += random.randint(-40, 40)
            m[0, 2] += cx - w / 2; m[1, 2] += cy - h / 2
            warped = cv2.warpAffine(img, m, (W, H)); mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), m, (W, H))
            bg[mask > 0] = warped[mask > 0]
            truth.append(cid)
        bg = np.clip(bg.astype(np.float32) * random.uniform(0.85, 1.05) + random.uniform(-10, 10), 0, 255).astype(np.uint8)
        okc, enc = cv2.imencode(".jpg", bg, [cv2.IMWRITE_JPEG_QUALITY, 75])
        scene = cv2.imdecode(enc, 1)
        t0 = time.time()
        res = R.find_cards(scene, templates, sift_q)
        t_all += time.time() - t0
        got = [r["id"] for r in res]
        tot += len(truth)
        ok += len(set(got) & set(truth))
        if sorted(got) != sorted(truth):
            wrong.append((truth, [(r["id"], r["inliers"], round(r["angle"])) for r in res]))
            cv2.imencode(".jpg", scene)[1].tofile(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"_fail_{k}_{trial}.jpg"))
    print(f"{k} 张/张照片: 命中 {ok}/{tot} ({ok/tot*100:.0f}%)  错误场景 {len(wrong)}/{N}  平均 {t_all/N:.2f}s")
    for w in wrong[:3]:
        print("   ", w)
