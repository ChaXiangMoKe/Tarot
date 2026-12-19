# -*- coding: utf-8 -*-
"""通用扫描版 PDF OCR（PP-OCRv5 识别模型）→ 逐页 JSON（断点续跑）。

用法: python ocr_book.py <pdf路径> <输出json> [起始页] [结束页] [DPI]
"""
import os, sys, json, time
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

PDF = sys.argv[1]
OUT = sys.argv[2]
BASE = os.path.dirname(os.path.abspath(__file__))
DPI = int(sys.argv[5]) if len(sys.argv) > 5 else 150
REC_MODEL = os.path.join(BASE, "models", "ch_PP-OCRv5_rec_mobile.onnx")

doc = pymupdf.open(PDF)
engine = RapidOCR(rec_model_path=REC_MODEL)

try:
    done = json.load(open(OUT, encoding="utf-8"))
except Exception:
    done = {}

start = int(sys.argv[3]) if len(sys.argv) > 3 else 1
end = int(sys.argv[4]) if len(sys.argv) > 4 else doc.page_count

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
