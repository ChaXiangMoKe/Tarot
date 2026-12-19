# -*- coding: utf-8 -*-
import os, sys, json, time, glob
from rapidocr_onnxruntime import RapidOCR
from PIL import Image
import numpy as np

IMG_DIR = r"D:/塔罗牌/Polly塔罗牌用户手册_图片版"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "polly_ocr_raw.json")
engine = RapidOCR()

files = sorted(f for f in os.listdir(IMG_DIR) if f.endswith('.jpg') and ('内文' in f) and not f.startswith('_'))
try:
    done = json.load(open(OUT, encoding='utf-8'))
except Exception:
    done = {}
for f in files:
    if f in done: continue
    t0 = time.time()
    im = np.array(Image.open(os.path.join(IMG_DIR, f)).convert('RGB'))
    res, _ = engine(im)
    lines = []
    if res:
        for box, text, score in res:
            xs = [p[0] for p in box]; ys = [p[1] for p in box]
            lines.append({"text": text, "score": round(float(score), 3),
                          "x0": round(min(xs), 1), "y0": round(min(ys), 1),
                          "x1": round(max(xs), 1), "y1": round(max(ys), 1)})
    done[f] = {"w": im.shape[1], "h": im.shape[0], "lines": lines, "sec": round(time.time() - t0, 1)}
    json.dump(done, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f, len(lines), done[f]["sec"], flush=True)
print("DONE", len(done))
