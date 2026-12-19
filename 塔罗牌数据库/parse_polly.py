# -*- coding: utf-8 -*-
"""解析 Polly 用户手册 OCR → 78 张牌主数据 polly_cards.json"""
import re, json, os

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "polly_ocr_raw.json")
OUT = os.path.join(BASE, "polly_cards.json")
raw = json.load(open(RAW, encoding="utf-8"))
# 人工核实补漏：P35「星币10」逆位首行（粉色字）整行被 OCR 漏识；放大原页确认文字为
# 「逆位：代表无法保有自己原来的东西，」——此处注入一条合成行，坐标与其下一行一致。
_p35 = raw["34_内文P35.jpg"]["lines"]
if not any(l["text"].startswith("：代表无法保有") for l in _p35):
    _p35.append({"text": "逆位：代表无法保有自己原来的东西，", "score": 0.99,
                 "x0": 382.0, "y0": 1105.0, "x1": 848.0, "y1": 1132.0})

def pageno(k):
    return int(k.split("内文P")[1][:2])

pages = sorted([k for k in raw if "内文P" in k and pageno(k) >= 5], key=pageno)
print("pages", len(pages), pageno(pages[0]), pageno(pages[-1]))

# ---------- 牌名标题 ----------
mpat = re.compile(r"^(\d{1,2})\s*[.。·]\s*([\u4e00-\u9fff]+)$")
npat = re.compile(r"^(权杖|圣杯|宝剑|星币)\s*(ACE|Ace|\d{1,2}|侍从|侍卫|骑士|女皇|王后|皇后|国王)$")
titles = {}
for k in pages:
    for l in sorted(raw[k]["lines"], key=lambda z: (z["y0"], z["x0"])):
        t = l["text"].strip().replace(" ", "")
        m = mpat.match(t) or npat.match(t)
        if m:
            titles.setdefault(pageno(k), []).append((round(l["y0"]), round(l["x0"]), t))

seq = []
for pg in sorted(titles):
    for y, x, t in sorted(titles[pg]):
        seq.append((pg, y, t))

# 补 OCR 漏掉的「权杖国王」：权杖女皇 之后、圣杯ACE 之前
names = [t for _, _, t in seq]
i = names.index("权杖女皇")
if names[i + 1] != "权杖国王":
    seq.insert(i + 1, (22, 1250, "权杖国王"))
names = [t for _, _, t in seq]
print("titles", len(names), "unique", len(set(names)))

def title_to_id(name):
    m = re.match(r"^(\d{1,2})[.。·](.+)$", name)
    if m:
        return f"major_{int(m.group(1)):02d}"
    m = npat.match(name)
    suit = {"权杖": "wands", "圣杯": "cups", "宝剑": "swords", "星币": "pentacles"}[m.group(1)]
    r = m.group(2)
    if r.upper() == "ACE": rk = "ace"
    elif r.isdigit(): rk = f"{int(r):02d}"
    else: rk = {"侍从": "page", "侍卫": "page", "骑士": "knight", "女皇": "queen", "王后": "queen", "皇后": "queen", "国王": "king"}[r]
    return f"{suit}_{rk}"

card_ids = [title_to_id(n) for n in names]
assert len(card_ids) == 78 and len(set(card_ids)) == 78

# ---------- 正文行 ----------
JUNK = re.compile(r"(o3opop|omopop|\.\.\.dodowo|[:：]?d[o0]d[o0]w[o0]|[:：]?d0080|[0-9oO]+s0+)")
body = []  # dict pg,y,x,text
for k in pages:
    pg = pageno(k)
    for l in sorted(raw[k]["lines"], key=lambda z: (z["y0"], z["x0"])):
        t = l["text"].strip()
        x0 = l["x0"]; y0 = l["y0"]
        if not t: continue
        if t.isascii(): continue
        if mpat.match(t.replace(" ", "")) or npat.match(t.replace(" ", "")): continue
        if y0 > 1295 and len(t) <= 4: continue
        if not (x0 <= 150 or x0 >= 345): continue
        if l["score"] < 0.5 and len(t) <= 5: continue
        t = JUNK.sub("", t).strip()
        if not t: continue
        body.append({"pg": pg, "y": y0, "x": x0, "y1": l["y1"], "text": t})

def is_marker(t, word):
    return t.startswith(word)

for w in ("正位", "逆位", "关键词"):
    print(w, sum(1 for b in body if b["text"].startswith(w)))
# 打印所有以 正/逆/关 开头但非标准词的行
for b in body:
    t = b["text"]
    if t[0] in "正逆关" and not t.startswith(("正位", "逆位", "关键词")):
        print("ODD MARKER:", b["pg"], round(b["y"]), t[:30])

# ---------- 分段 ----------
idx_u = [i for i, b in enumerate(body) if b["text"].startswith("正位")]
idx_r = [i for i, b in enumerate(body) if b["text"].startswith("逆位")]
idx_k = [i for i, b in enumerate(body) if b["text"].startswith("关键词")]
print("markers", len(idx_u), len(idx_r), len(idx_k))
assert len(idx_u) == 78 and len(idx_r) == 78 and len(idx_k) == 22

def strip_lead(t, word):
    t = t[len(word):]
    return t.lstrip("：: ")

starts = []
for ci, cid in enumerate(card_ids):
    up = idx_u[ci]
    if cid.startswith("major_"):
        # 关键词行位于 up 之前；向上回溯同一栏的 intro
        kpos = max(j for j in idx_k if j < up)
        # 检查中间没有其他 正位/逆位
        s = kpos
        while s - 1 >= 0:
            p = body[s - 1]
            c = body[s]
            if p["text"].startswith(("正位", "逆位", "关键词")): break
            if p["pg"] != c["pg"]: break
            if p["x"] < 345: break
            if c["y"] - p["y1"] > 38: break
            s -= 1
        starts.append(s)
    else:
        starts.append(up)

cards = []
for ci, cid in enumerate(card_ids):
    up = idx_u[ci]; rv = idx_r[ci]
    assert up < rv, cid
    nxt = starts[ci + 1] if ci + 1 < len(card_ids) else len(body)
    assert rv < nxt, (cid, rv, nxt)
    prefix = body[starts[ci]:up]
    up_lines = body[up:rv]
    rev_lines = body[rv:nxt]
    # 拆 prefix（大牌：intro + 关键词）
    kw = ""; intro = ""
    if prefix:
        kpos = next((j for j, b in enumerate(prefix) if b["text"].startswith("关键词")), None)
        if kpos is None:
            print("NO KW IN PREFIX", cid, [b["text"][:20] for b in prefix])
            intro = "".join(b["text"] for b in prefix)
        else:
            intro = "".join(b["text"] for b in prefix[:kpos])
            kw = strip_lead(prefix[kpos]["text"], "关键词") + "".join(b["text"] for b in prefix[kpos+1:])
    up_txt = strip_lead(up_lines[0]["text"], "正位") + "".join(b["text"] for b in up_lines[1:])
    rev_txt = strip_lead(rev_lines[0]["text"], "逆位") + "".join(b["text"] for b in rev_lines[1:])
    cards.append({"id": cid, "polly_title": names[ci], "intro": intro, "keywords": kw, "upright": up_txt, "reversed": rev_txt})

json.dump(cards, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT, "cards", len(cards), "chars", sum(len(c["upright"]) + len(c["reversed"]) + len(c["intro"]) + len(c["keywords"]) for c in cards))
# 诊断
for c in cards:
    flag = []
    if not c["upright"]: flag.append("NO-UP")
    if not c["reversed"]: flag.append("NO-REV")
    if c["id"].startswith("major_") and not c["keywords"]: flag.append("NO-KW")
    if c["id"].startswith("major_") and not c["intro"]: flag.append("NO-INTRO")
    if c["id"].startswith("minor_") or c["id"].split("_")[0] != "major":
        if c["keywords"] or c["intro"]: flag.append("EXTRA-INTRO")
    if flag: print("FLAG", c["id"], c["polly_title"], flag, len(c["keywords"]), len(c["intro"]))
print("done")
