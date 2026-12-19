# -*- coding: utf-8 -*-
"""合并《跟着大师学塔罗》三份 OCR JSON -> 大师塔罗_ocr.json，并整理为技能参考文本 12-跟着大师学塔罗_OCR.md"""
import json, io, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = r"C:/Users/cwl/.workbuddy/skills/tarot-card-reference/references/books"
sys.path.insert(0, BASE)
from opencc import OpenCC

_T2S = OpenCC("t2s")
_ZHU_RE = re.compile("|".join(["著作", "著名", "显著", "著述", "土著", "名著", "卓著", "昭著", "编著", "原著",
                               "著者", "著称", "著录", "巨著", "论著", "遗著", "译著", "专著"]))
_JIE_RE = re.compile("慰藉|狼藉")


def fix_zhe(s):
    out, last = [], 0
    for m in _ZHU_RE.finditer(s):
        out.append(s[last:m.start()].replace("著", "着"))
        out.append(m.group(0)); last = m.end()
    out.append(s[last:].replace("著", "着"))
    return "".join(out)


def fix_jie(s):
    out, last = [], 0
    for m in _JIE_RE.finditer(s):
        out.append(s[last:m.start()].replace("藉", "借"))
        out.append(m.group(0)); last = m.end()
    out.append(s[last:].replace("藉", "借"))
    return "".join(out)


def simp(s):
    return fix_jie(fix_zhe(_T2S.convert(s)))


def merge():
    d = {}
    for s in "abc":
        d.update(json.load(io.open(os.path.join(BASE, "大师塔罗_ocr_%s.json" % s), encoding="utf-8")))
    json.dump(d, io.open(os.path.join(BASE, "大师塔罗_ocr.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    return d


def main():
    d = merge()
    out = []
    for k in sorted(d, key=lambda x: int(x)):
        p = d[k]
        h = p["h"]
        lines = [l for l in p["lines"] if l["text"].strip()]
        # 去页眉页脚：顶部 95px 内的页码/章名，底部 60px 内页码
        lines = [l for l in lines if not (l["y1"] < 98 or l["y0"] > h - 62)]
        if not lines:
            continue
        left = min(l["x0"] for l in lines)
        buf, prev_y1 = [], None
        for l in lines:
            t = l["text"].strip()
            if re.fullmatch(r"[\d\s]{1,4}", t):
                continue
            indented = (l["x0"] - left) > 18
            gap = prev_y1 is not None and (l["y0"] - prev_y1) > 13
            if (indented or gap) and buf:
                out.append("".join(buf) + "\n"); buf = []
            if len(t) <= 16 and l["x0"] > left + 60 and not re.search(r"[。，、；：”」）？?！!]$", t):
                if buf:
                    out.append("".join(buf) + "\n"); buf = []
                out.append("\n### " + t + "\n")
                prev_y1 = l["y1"]
                continue
            buf.append(t)
            prev_y1 = l["y1"]
        if buf:
            out.append("".join(buf) + "\n")
        out.append("")
    txt = simp("\n".join(out))
    txt = re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"
    head = ("# 《跟着大师学塔罗》（繁体横版扫描，416 页）OCR\n\n"
            "> 来源：`D:/Down/《跟着大师学塔罗》繁体横版.pdf`（416 页扫描版，无文字层）。三路并行 PP-OCRv5 全本 OCR（1–140 / 141–280 / 281–416），\n"
            "> 合并后按行缩进/行距断段、短行作小标题，页眉页码已滤除，繁转简。\n"
            "> ⚠️ 原书以练习与工作表为主、图文混排，扫描识别误差较多（形近字/漏字），仅作检索参考，引用前对照原书。\n\n")
    path = os.path.join(OUT, "12-跟着大师学塔罗_OCR.md")
    io.open(path, "w", encoding="utf-8").write(head + txt)
    print("12", os.path.getsize(path), "bytes", len(txt), "chars pages", len(d))


if __name__ == "__main__":
    main()
