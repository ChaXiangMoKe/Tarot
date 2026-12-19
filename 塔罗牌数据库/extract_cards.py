# -*- coding: utf-8 -*-
"""从 Polly 手册页图裁出 78 张牌面，输出 card_images/<序号>_<id>.jpg"""
import os, json, re
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
IMGDIR = os.path.join(os.path.dirname(BASE), "Polly塔罗牌用户手册_图片版")
OUTDIR = os.path.join(BASE, "card_images")
os.makedirs(OUTDIR, exist_ok=True)
raw = json.load(open(os.path.join(BASE, "polly_ocr_raw.json"), encoding="utf-8"))

# ---- 1. 牌名顺序（同 parse_polly.py）----
def pageno(k): return int(k.split("内文P")[1][:2])
pages = sorted([k for k in raw if "内文P" in k and pageno(k) >= 5], key=pageno)

mpat = re.compile(r"^(\d{1,2})\s*[.。·]\s*([\u4e00-\u9fff]+)$")
npat = re.compile(r"^(权杖|圣杯|宝剑|星币)\s*(ACE|Ace|\d{1,2}|侍从|侍卫|骑士|女皇|王后|皇后|国王)$")
def title_to_id(name):
    m = re.match(r"^(\d{1,2})[.。·](.+)$", name)
    if m: return f"major_{int(m.group(1)):02d}"
    m = npat.match(name)
    suit = {"权杖": "wands", "圣杯": "cups", "宝剑": "swords", "星币": "pentacles"}[m.group(1)]
    r = m.group(2)
    if r.upper() == "ACE": rk = "ace"
    elif r.isdigit(): rk = f"{int(r):02d}"
    else: rk = {"侍从": "page", "侍卫": "page", "骑士": "knight", "女皇": "queen", "王后": "queen", "皇后": "queen", "国王": "king"}[r]
    return f"{suit}_{rk}"

seq = []
for k in pages:
    pg = pageno(k)
    ts = []
    for l in sorted(raw[k]["lines"], key=lambda z: (z["y0"], z["x0"])):
        t = l["text"].strip().replace(" ", "")
        if mpat.match(t) or npat.match(t):
            ts.append((l["y0"], t))
    ts.sort(key=lambda z: z[0])
    if pg == 22 and not any(t == "权杖国王" for _, t in ts):
        i = [t for _, t in ts].index("权杖女皇")
        ts.insert(i + 1, (0, "权杖国王"))
    seq += [(pg, t) for _, t in ts]
card_ids = [title_to_id(t) for _, t in seq]
assert len(card_ids) == 78 and len(set(card_ids)) == 78, len(card_ids)
from collections import defaultdict
by_page = defaultdict(list)
for (pg, t), cid in zip(seq, card_ids): by_page[pg].append(cid)

# ---- 2. 每页检测插画框 ----
def detect(fn):
    a = np.asarray(Image.open(os.path.join(IMGDIR, fn)).convert("RGB")).astype(np.int16)
    sub = a[:, 110:345]
    m = (sub.max(2) - sub.min(2)) > 15
    rows = m.sum(1); on = rows > 45
    segs = []; st = None
    for y in range(len(on)):
        if on[y] and st is None: st = y
        elif not on[y] and st is not None: segs.append([st, y]); st = None
    if st is not None: segs.append([st, len(on)])
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < 15: merged[-1][1] = s[1]
        else: merged.append(s)
    boxes = []
    for y0, y1 in merged:
        if y1 - y0 < 80: continue
        cols = m[y0:y1].sum(0); xs = np.where(cols > (y1 - y0) * 0.25)[0]
        if len(xs) >= 50:
            boxes.append([int(xs[0]) + 110, int(y0), int(xs[-1]) + 1 + 110, int(y1)])
    return boxes, a.shape[1]

result = []
for k in pages:
    pg = pageno(k); fn = k
    boxes, W = detect(fn)
    boxes.sort(key=lambda b: (b[1], b[0]))
    want = by_page[pg]
    assert len(boxes) == len(want), (fn, len(boxes), len(want), boxes, want)
    for cid, (x0, y0, x1, y1) in zip(want, boxes):
        # 双图并排（如 P22 权杖骑士）：按列投影拆成两图后合并为一个宽框
        if (x1 - x0) > 230:
            im = Image.open(os.path.join(IMGDIR, fn)).convert("RGB")
            sub = np.asarray(im).astype(np.int16)[y0:y1, 60:420]
            mm = (sub.max(2) - sub.min(2)) > 15
            cols = mm.sum(0); used = cols > 20
            cs = []; st = None
            for x in range(len(used)):
                if used[x] and st is None: st = x
                elif not used[x] and st is not None: cs.append((st + 60, x + 60)); st = None
            if st is not None: cs.append((st + 60, len(used) + 60))
            cs = [c for c in cs if c[1] - c[0] > 60]
            if len(cs) >= 2:
                x0, x1 = cs[0][0], cs[-1][1]
                x0 = max(0, x0 - 4); x1 = min(W, x1 + 4)
        result.append({"id": cid, "page": pg, "file": fn, "box": [x0, y0, x1, y1]})

print("total boxes", len(result))
# 尺寸分布
from collections import Counter
print(Counter((r["box"][2] - r["box"][0], r["box"][3] - r["box"][1]) for r in result).most_common(8))

# ---- 3. 裁剪保存 ----
for i, r in enumerate(result):
    x0, y0, x1, y1 = r["box"]
    im = Image.open(os.path.join(IMGDIR, r["file"])).convert("RGB")
    pad = 2
    crop = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    out = os.path.join(OUTDIR, f"{i:02d}_{r['id']}.jpg")
    crop.save(out, quality=92, subsampling=1)
    r["out"] = out; r["size"] = crop.size
json.dump(result, open(os.path.join(BASE, "card_images", "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", len(result), "to", OUTDIR)
print("total bytes", sum(os.path.getsize(r["out"]) for r in result))
for r in result:
    if abs(r["size"][0] - 195) > 8 or abs(r["size"][1] - 283) > 8:
        print("ODD SIZE", r["id"], r["size"], r["box"])
