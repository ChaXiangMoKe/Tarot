# -*- coding: utf-8 -*-
"""OCR《78度的智慧》中文珍藏版 PDF（422 页扫描版）→ 78ocr_raw.json（断点续跑）。

用法: python ocr_78.py [起始页] [结束页]
"""
import os, sys, json, time
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

PDF = r"E:\baiduwangpan\78度的智慧(中文珍藏版)(1).pdf"
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "78ocr_raw.json")
DPI = 150
# 默认 RapidOCR 的 ch_PP-OCRv3 识别器对繁体书识别错误多；换 PP-OCRv5 中文模型（简繁通吃）
REC_MODEL = os.path.join(BASE, "models", "ch_PP-OCRv5_rec_mobile.onnx")

doc = pymupdf.open(PDF)
engine = RapidOCR(rec_model_path=REC_MODEL)

try:
    done = json.load(open(OUT, encoding="utf-8"))
except Exception:
    done = {}

start = int(sys.argv[1]) if len(sys.argv) > 1 else 1
end = int(sys.argv[2]) if len(sys.argv) > 2 else doc.page_count

for pno in range(start - 1, min(end, doc.page_count)):
    key = str(pno + 1)
    if key in done:
        continue
    t0 = time.time()
    pix = doc[pno].get_pixmap(dpi=DPI)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 1:
        img = np.repeat(img, 3, axis=2)
    res, _ = engine(img)
    lines = []
    if res:
        for box, text, score in res:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            lines.append({"text": text, "score": round(float(score), 3),
                          "x0": round(min(xs), 1), "y0": round(min(ys), 1),
                          "x1": round(max(xs), 1), "y1": round(max(ys), 1)})
    done[key] = {"page": pno + 1, "w": pix.width, "h": pix.height,
                 "lines": lines, "sec": round(time.time() - t0, 1)}
    json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"p{pno+1} lines={len(lines)} {done[key]['sec']}s", flush=True)

print("DONE", len(done), flush=True)
