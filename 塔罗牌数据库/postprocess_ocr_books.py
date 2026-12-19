# -*- coding: utf-8 -*-
"""把扫描版 OCR 结果（塔罗奥义 / 塔罗时刻）整理为参考文本 md，写到技能 references/books/。"""
import json, io, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = r"C:/Users/cwl/.workbuddy/skills/tarot-card-reference/references/books"
sys.path.insert(0, BASE)
from opencc import OpenCC

_T2S = OpenCC("t2s")
_ZHU_RE = re.compile("|".join(["著作", "著名", "显著", "著述", "土著", "名著", "卓著", "昭著", "编著", "原著", "著者", "著称", "著录", "巨著", "论著", "遗著", "译著", "专著"]))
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


# ---------------- 塔罗奥义（单栏、行缩进断段） ----------------
def do_oryi():
    d = json.load(io.open(os.path.join(BASE, "塔罗奥义_ocr.json"), encoding="utf-8"))
    out = []
    for k in sorted(d, key=lambda x: int(x)):
        p = d[k]
        lines = [l for l in p["lines"] if l["text"].strip()]
        if not lines:
            continue
        left = min(l["x0"] for l in lines)
        buf, prev_y1 = [], None
        for l in lines:
            t = l["text"].strip()
            if re.fullmatch(r"\d{1,3}", t):
                continue
            indented = (l["x0"] - left) > 16
            gap = prev_y1 is not None and (l["y0"] - prev_y1) > 14
            if (indented or gap) and buf:
                out.append("".join(buf) + "\n"); buf = []
            # 短行居中 → 小标题
            if len(t) <= 14 and l["x0"] > left + 40 and not re.search(r"[。，、；：”」）]$", t):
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
    txt = "\n".join(out)
    txt = re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"
    head = ("# 《塔罗奥义》（云峰 编著，陕西师范大学出版社）\n\n"
            "> 扫描版（262 页）全本 OCR，PP-OCRv5，简体。按行缩进断段、短行作小标题。\n"
            "> ⚠️ 扫描识别误差较多（形近字/漏字，如「捍卫」→「挥卫」），仅作检索参考，引用前对照原书。\n\n")
    path = os.path.join(OUT, "10-塔罗奥义_云峰_OCR.md")
    io.open(path, "w", encoding="utf-8").write(head + txt)
    print("10", os.path.getsize(path), "bytes", len(txt), "chars")


# ---------------- 塔罗时刻（双栏：先左栏后右栏） ----------------
LABELS = ["正位的含意", "逆位的含意", "象征意义", "基本的含意", "感情及婚姻", "工作及学业", "健康及美容", "娱乐及兴趣", "人际关系", "别名"]


def do_shike():
    d = json.load(io.open(os.path.join(BASE, "塔罗时刻_ocr.json"), encoding="utf-8"))
    out = []
    for k in sorted(d, key=lambda x: int(x)):
        p = d[k]
        w = p["w"]
        lines = [l for l in p["lines"] if l["text"].strip()]
        if not lines:
            continue
        mid = w * 0.5
        cols = {0: [], 1: []}
        for l in lines:
            cols[0 if l["x0"] < mid else 1].append(l)
        for c in (0, 1):
            cl = sorted(cols[c], key=lambda l: (l["y0"], l["x0"]))
            buf = []
            for l in cl:
                t = l["text"].strip()
                if re.fullmatch(r"[塔罗时刻大阿尔克纳小阿尔克纳]+", t):
                    continue
                if re.fullmatch(r"\d{1,3}", t):
                    continue
                if any(t.startswith(x) for x in LABELS) and buf:
                    out.append("".join(buf) + "\n"); buf = []
                buf.append(t)
            if buf:
                out.append("".join(buf) + "\n")
        out.append("")
    txt = simp("\n".join(out))
    txt = re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"
    head = ("# 《塔罗时刻》牌意部分（碧水行云）\n\n"
            "> 扫描版牌意部分（57 页）OCR，PP-OCRv5，繁体转简体。原书双栏排版，已按「先左栏、后右栏」重排；页眉「塔罗时刻 / 大阿尔克纳」已滤除。\n"
            "> ⚠️ 扫描识别误差较多（如「白痴」→「门痴」、「自由」→「白由」），且偶有双栏行序错位；仅作检索参考，引用前对照原书。\n\n")
    path = os.path.join(OUT, "11-塔罗时刻_牌意部分_OCR.md")
    io.open(path, "w", encoding="utf-8").write(head + txt)
    print("11", os.path.getsize(path), "bytes", len(txt), "chars")


if __name__ == "__main__":
    do_oryi()
    do_shike()
