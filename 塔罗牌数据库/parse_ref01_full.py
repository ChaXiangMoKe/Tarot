# -*- coding: utf-8 -*-
"""用《塔罗葵花宝典》简体文字完整版（E:/fanju/塔罗葵花宝典.pdf，101 页，文字层）
重建 ref01 数据：ref01_sections.json + 01-塔罗葵花宝典_完整版.md

与旧版区别：旧版是 2004 原书扫描 OCR（繁体，18 张标注「（部分）」）；
本版 78 张完整（宫廷牌有牌面描述/人物/事件/逆位解析）。本书用「钱币」不用「星币」。
"""
import os, re, json
import pymupdf

BASE = os.path.dirname(os.path.abspath(__file__))
PDF = r"E:/fanju/塔罗葵花宝典.pdf"
OUT_JSON = os.path.join(BASE, "ref01_sections.json")
OUT_MD = os.path.join(BASE, "01-塔罗葵花宝典_完整版.md")

doc = pymupdf.open(PDF)
lines = []          # (page, text)
for p in range(doc.page_count):
    for ln in doc[p].get_text().split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        if re.fullmatch(r"\d+\s*/\s*101", ln):       # 页眉 "N / 101"
            continue
        lines.append((p + 1, ln))

MAJ = [(0, "愚人"), (1, "魔术师"), (2, "女祭司"), (3, "皇后"), (4, "皇帝"), (5, "教宗"),
       (6, "恋人"), (7, "战车"), (8, "力量"), (9, "隐士"), (10, "命运之轮"), (11, "正义"),
       (12, "吊人"), (13, "死神"), (14, "节制"), (15, "恶魔"), (16, "塔"), (17, "星星"),
       (18, "月亮"), (19, "太阳"), (20, "审判"), (21, "世界")]
SUITS = [("权杖", "wands"), ("圣杯", "cups"), ("宝剑", "swords"), ("钱币", "pentacles")]
NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
COURTS = [("侍者", "page"), ("骑士", "knight"), ("王后", "queen"), ("国王", "king")]

anchors = []      # (idx, cid)
cur = 0


def find(start, pred):
    for i in range(start, len(lines)):
        if pred(lines[i][1]):
            return i
    return None


for num, cn in MAJ:
    i = find(cur, lambda l, n=num, c=cn: bool(
        re.match(rf"^\s*{n}\s+.*{re.escape(c)}", l) and ("（" in l or "(" in l) and len(l) < 130))
    if i is None:
        raise SystemExit(f"missing major {num} {cn}")
    anchors.append((i, f"major_{num:02d}"))
    cur = i + 1

for scn, sc in SUITS:
    for nm in NUMS:
        i = find(cur, lambda l, s=scn, n=nm: l.startswith(s + n) and len(l) < 90
                 and l[len(s + n):len(s + n) + 1] in "（(:：")
        if i is None:
            raise SystemExit(f"missing {scn}{nm}")
        _idx = NUMS.index(nm)
        anchors.append((i, f"{sc}_{'ace' if _idx == 0 else format(_idx + 1, '02d')}"))
        cur = i + 1
    for ccn, cr in COURTS:
        i = find(cur, lambda l, s=scn, c=ccn: l.startswith(s + c) and len(l) < 90
                 and l[len(s + c):len(s + c) + 1] in "（(:：")
        if i is None:
            raise SystemExit(f"missing {scn}{ccn}")
        anchors.append((i, f"{sc}_{cr}"))
        cur = i + 1

assert len(anchors) == 78, len(anchors)
END = find(anchors[-1][0], lambda l: l == "练习题")   # 钱币国王之后是「练习题」
assert END


def clean_title(first):
    t = first.split("（")[0].split("(")[0]
    return re.sub(r"^\s*\d+\s+", "", t).strip()


sections = {}
for k, (i, cid) in enumerate(anchors):
    j = anchors[k + 1][0] if k + 1 < len(anchors) else END
    seg = [x[1] for x in lines[i:j]]
    first = seg[0]
    body = seg[1:]
    # 去掉段尾混入的下一组标题（如「圣杯牌组」）
    while body and body[-1].strip() in ("权杖牌组", "圣杯牌组", "宝剑牌组", "钱币牌组"):
        body.pop()
    text = first + "\n" + "\n".join(body)
    sections[cid] = {
        "title": clean_title(first),
        "text": text,
        "partial": False,
        "page": lines[i][0],
    }

json.dump(sections, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- 全书 md（技能 references 用） ----------
allt = []
for p in range(doc.page_count):
    for ln in doc[p].get_text().split("\n"):
        t = ln.strip()
        if not t or re.fullmatch(r"\d+\s*/\s*101", t):
            continue
        allt.append(t)
open(OUT_MD, "w", encoding="utf-8").write("# 塔罗葵花宝典（简体文字完整版）\n\n" + "\n".join(allt) + "\n")

print("sections:", len(sections), "chars:", sum(len(v["text"]) for v in sections.values()))
for cid in ["major_00", "wands_king", "pentacles_king"]:
    print(cid, "|", sections[cid]["title"], "|", len(sections[cid]["text"]), "| p", sections[cid]["page"])
print("tail:", repr(sections["pentacles_king"]["text"][-120:]))
print("has 部分:", sum(1 for v in sections.values() if "（部分）" in v["text"]))
