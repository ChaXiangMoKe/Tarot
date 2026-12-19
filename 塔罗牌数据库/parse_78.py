# -*- coding: utf-8 -*-
"""解析《78度的智慧》OCR → 78_sections.json（78 张牌段落）+ 03-78度的智慧.md（全本文字）

来源：E:\\baiduwangpan\\78度的智慧(中文珍藏版)(1).pdf（422 页扫描，繁体横排）
OCR：78ocr_raw.json（RapidOCR + PP-OCRv5 中文识别模型，150dpi）
"""
import json, re, os
from difflib import SequenceMatcher
from opencc import OpenCC

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "78ocr_raw.json")
OUT_JSON = os.path.join(BASE, "78_sections.json")
OUT_MD = os.path.join(BASE, "03-78度的智慧_全书.md")

cc = OpenCC("t2s")
raw = json.load(open(RAW, encoding="utf-8"))
PAGES = sorted(raw, key=int)

# ---------- 书名表（书本用名：繁体） ----------
MAJOR = [
    ("major_00", "愚人", "THE FOOL"),
    ("major_01", "魔法師", "THE MAGICIAN"),
    ("major_02", "女祭司", "THE HIGH PRIESTESS"),
    ("major_03", "皇后", "THE EMPRESS"),
    ("major_04", "皇帝", "THE EMPEROR"),
    ("major_05", "教皇", "THE HIEROPHANT"),
    ("major_06", "戀人", "THE LOVERS"),
    ("major_07", "戰車", "THE CHARIOT"),
    ("major_08", "力量", "STRENGTH"),
    ("major_09", "隱士", "THE HERMIT"),
    ("major_10", "命運之輪", "THE WHEEL OF FORTUNE"),
    ("major_11", "正義", "JUSTICE"),
    ("major_12", "吊人", "THE HANGED MAN"),
    ("major_13", "死神", "DEATH"),
    ("major_14", "節制", "TEMPERANCE"),
    ("major_15", "惡魔", "THE DEVIL"),
    ("major_16", "塔", "THE TOWER"),
    ("major_17", "星星", "THE STAR"),
    ("major_18", "月亮", "THE MOON"),
    ("major_19", "太陽", "THE SUN"),
    ("major_20", "審判", "JUDGEMENT"),
    ("major_21", "世界", "THE WORLD"),
]
SUIT_TRAD = [("wands", "權杖", "Wands"), ("cups", "聖杯", "Cups"),
             ("swords", "寶劍", "Swords"), ("pentacles", "五角星", "Pentacles")]
COURT = [("king", "國王", "King"), ("queen", "王后", "Queen"),
         ("knight", "騎士", "Knight"), ("page", "侍衛", "Page")]
NUMCN = ["十", "九", "八", "七", "六", "五", "四", "三", "二"]
NUMEN = ["Ten", "Nine", "Eight", "Seven", "Six", "Five", "Four", "Three", "Two"]

CATALOG = []  # (id, cn_trad, en)
for cid, cn, en in MAJOR:
    CATALOG.append((cid, cn, en))
for sc, scn, sen in SUIT_TRAD:
    for rk, rcn, ren in COURT:
        CATALOG.append((f"{sc}_{rk}", scn + rcn, f"{ren} of {sen}"))
    for cn_num, en_num, num in zip(NUMCN, NUMEN, range(10, 1, -1)):
        CATALOG.append((f"{sc}_{num:02d}", scn + cn_num, f"{en_num} of {sen}"))
    CATALOG.append((f"{sc}_ace", scn + "王牌", f"Ace of {sen}"))
assert len(CATALOG) == 78

BY_CN = {cc.convert(cn): cid for cid, cn, en in CATALOG}
BY_EN = {re.sub(r"[^A-Z]", "", en.upper()): cid for cid, cn, en in CATALOG}

# ---------- 行过滤 ----------
FOOT_RE = re.compile(r"(78度的智慧|^大阿卡|^小阿卡|^大阿卡納|^小阿卡納)")
CAP_RE = re.compile(r"^[（(]?\s*(?:圖|图|圆|圓)\s*[〇零一二三四五六七八九十百0-9]+\s*[)）]?$")
FIG_RE = re.compile(r"^[（(]?[a-z][)）]?$")

def clean_lines(v):
    h = v["h"]; out = []
    for l in v["lines"]:
        t = l["text"].strip()
        if not t: continue
        if l["y1"] <= 80: continue                      # 页眉水印
        if l["y0"] >= h - 95: continue                   # 页脚
        if FOOT_RE.search(t) and l["y0"] > h * 0.82: continue
        if t in ("皇家圣学院",): continue
        if "strc" in t.lower() or "taobao" in t.lower(): continue
        if CAP_RE.match(t): continue
        if FIG_RE.match(t): continue
        out.append(l)
    out.sort(key=lambda z: (z["y0"], z["x0"]))
    return out

CLEAN = {p: clean_lines(raw[p]) for p in PAGES}

# ---------- 找标题 ----------
anchors = {}   # cid -> (page, line_index, raw_y)
for p in PAGES:
    v = raw[p]; W = v["w"]
    for i, l in enumerate(CLEAN[p]):
        t = re.sub(r"\s+", "", l["text"])
        ts = cc.convert(t)
        if ts in BY_CN:
            cx = (l["x0"] + l["x1"]) / 2
            if abs(cx - W / 2) < W * 0.2 and l["x1"] - l["x0"] < W * 0.45:
                cid = BY_CN[ts]
                if cid not in anchors:
                    anchors[cid] = (p, i, l["y0"])
print("titles by CN:", len(anchors))

# 缺失的用英文标题行补（例如「塔」单字中文标题 OCR 漏检）
missing = [cid for cid, _, _ in CATALOG if cid not in anchors]
print("missing after CN:", missing)
for cid in missing:
    en = next(e for c, _, e in CATALOG if c == cid)
    key = re.sub(r"[^A-Z]", "", en.upper())
    # 在相邻已定位牌之间的页范围内找英文行
    idx = [c for c, _, _ in CATALOG].index(cid)
    prev_a = next((anchors[c] for c, _, _ in reversed(CATALOG[:idx]) if c in anchors), None)
    next_a = next((anchors[c] for c, _, _ in CATALOG[idx + 1:] if c in anchors), None)
    p0 = int(prev_a[0]) if prev_a else 18
    p1 = int(next_a[0]) if next_a else 320
    best = None
    for p in PAGES:
        if not (p0 <= int(p) <= p1): continue
        for i, l in enumerate(CLEAN[p]):
            tt = re.sub(r"[^A-Z]", "", l["text"].upper())
            if len(tt) < 4: continue
            r = SequenceMatcher(None, tt, key).ratio()
            if r >= 0.72 and (best is None or r > best[0]):
                best = (r, p, i, l["y0"], l["text"])
    if best:
        anchors[cid] = (best[1], best[2], best[3])
        print("  EN fallback:", cid, best[4], best[0])

assert len(anchors) == 78, [c for c, _, _ in CATALOG if c not in anchors]

# ---------- 按顺序切成 78 段 ----------
order = []
for cid, cn, en in CATALOG:
    p, i, y = anchors[cid]
    order.append((cid, p, i, y))

segments = {}
for k, (cid, p, i, y) in enumerate(order):
    if k + 1 < len(order):
        _, p2, i2, _ = order[k + 1]
    else:
        p2, i2 = "316", 0
    if cid == "major_21":
        p2, i2 = "183", 0   # 世界之后到「第二部分」扉页前为止
    paras = []
    cur = []
    started = False
    for pg in PAGES:
        if int(pg) < int(p) or int(pg) > int(p2): continue
        lines = CLEAN[pg]
        if pg == p:
            lines = lines[i:]          # 从标题行开始
        if pg == p2:
            lines = lines[:i2]
        if not lines: continue
        # 页面左边界（正文的 x0 中位数）
        x0s = sorted(l["x0"] for l in lines if len(l["text"]) > 3)
        left = x0s[len(x0s) // 2] if x0s else 0
        for l in lines:
            t = l["text"].strip()
            if not t: continue
            if not started:
                # 跳过标题行与其后的英文行
                if (pg, l["y0"]) == (p, y):
                    started = True
                continue
            cjk = sum(1 for ch in t if "\u4e00" <= ch <= "\u9fff")
            nch = len(re.sub(r"\s", "", t))
            if nch and cjk / nch < 0.45: continue        # 标点符号垃圾行
            if l["score"] < 0.62 and nch < 20: continue
            # 跳过英文标题行 / 大写字母行（牌图内文字）
            if re.fullmatch(r"[A-Za-z0-9\s\.\'’\-\(\)]+", t) and len(t) < 40:
                continue
            if t.upper().startswith(("THE ", "KING ", "QUEEN", "KNIGHT", "PAGE", "ACE ", "TWO ", "THREE", "FOUR", "FIVE", "SIX ", "SEVEN", "EIGHT", "NINE ", "TEN ")) and len(t) < 40:
                continue
            indent = l["x0"] - left > 26
            if indent and cur:
                paras.append("".join(cur)); cur = []
            cur.append(t)
    if cur: paras.append("".join(cur))
    text = "\n".join(x for x in paras if x.strip())
    segments[cid] = {
        "id": cid,
        "title": cc.convert(next(cn for c, cn, _ in CATALOG if c == cid)),
        "title_en": next(en for c, _, en in CATALOG if c == cid),
        "chapter": "",
        "page": int(p),
        "text": text,
    }

# 章节归属（按章节起始页区间）
CH = [
    (43, 63, "第三章 揭开序幕的大牌：象征与原型"),
    (64, 96, "第四章 世俗序列"),
    (97, 143, "第五章 转向内在"),
    (144, 182, "第六章 伟大的旅程"),
    (203, 229, "第七章 权杖"),
    (230, 256, "第八章 圣杯"),
    (257, 283, "第九章 宝剑"),
    (284, 315, "第十章 五角星"),
]
for cid, s in segments.items():
    for a, b, name in CH:
        if a <= s["page"] <= b:
            s["chapter"] = name
            break

json.dump(segments, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- 诊断 ----------
tot = sum(len(s["text"]) for s in segments.values())
print("chars total:", tot)
for cid, cn, en in CATALOG:
    s = segments[cid]
    flag = "" if s["chapter"] else "NO-CH"
    if len(s["text"]) < 150: flag += " SHORT"
    if flag: print("FLAG", cid, cn, len(s["text"]), flag)
print("sample:", segments["major_01"]["text"][:200].replace("\n", " / "))
