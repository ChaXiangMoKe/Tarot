# -*- coding: utf-8 -*-
"""从《其实你已经很塔罗了》Markdown 抽取 78 张牌义 -> JSON + CSV。
源文件只读；输出到脚本所在目录。
"""
import re, os, json, csv

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = r"D:\AiWork\_backup\塔罗参考资料\02-其实你已经很塔罗了.md"

# ---------- 规范名映射 ----------
MAJOR_CANON = {
    0:  ("愚人", "The Fool", ["愚者"]),
    1:  ("魔术师", "The Magician", ["魔法师"]),
    2:  ("女祭司", "The High Priestess", ["女教皇"]),
    3:  ("皇后", "The Empress", ["女皇"]),
    4:  ("皇帝", "The Emperor", []),
    5:  ("教皇", "The Hierophant", ["教宗"]),
    6:  ("恋人", "The Lovers", ["恋人牌"]),
    7:  ("战车", "The Chariot", []),
    8:  ("力量", "Strength", []),
    9:  ("隐士", "The Hermit", []),
    10: ("命运之轮", "Wheel of Fortune", ["命运之轮"]),
    11: ("正义", "Justice", []),
    12: ("倒吊人", "The Hanged Man", ["悬吊者"]),
    13: ("死亡", "Death", []),
    14: ("节制", "Temperance", []),
    15: ("魔鬼", "The Devil", []),
    16: ("高塔", "The Tower", []),
    17: ("星星", "The Star", []),
    18: ("月亮", "The Moon", []),
    19: ("太阳", "The Sun", []),
    20: ("审判", "Judgement", []),
    21: ("世界", "The World", []),
}

SUIT = {
    "权杖": ("Wands", "wands", "火"),
    "圣杯": ("Cups", "cups", "水"),
    "宝剑": ("Swords", "swords", "风"),
    "五角星": ("Pentacles", "pentacles", "土"),
}
PIP_NUM = {"二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
PIP_EN = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"}
COURT = {"侍卫": ("Page", "page"), "骑士": ("Knight", "knight"), "皇后": ("Queen", "queen"), "国王": ("King", "king")}

# ---------- 解析 ----------
lines = open(SRC, encoding="utf-8").read().split("\n")
major_re = re.compile(r"^(?:###\s*)?(\d{1,2})\s+([^\s（(]+)（([^）]+)）\s*$")
minor_re = re.compile(r"^###\s+(权杖|圣杯|宝剑|五角星)(王牌|[二三四五六七八九十]+|侍卫|骑士|皇后|国王)\s*$")

starts = []
for i, l in enumerate(lines):
    m = major_re.match(l)
    if m and 0 <= int(m.group(1)) <= 21:
        starts.append((i, "major", int(m.group(1)), m.group(2), m.group(3)))
        continue
    m = minor_re.match(l)
    if m:
        starts.append((i, "minor", m.group(1), m.group(2), None))

assert len(starts) == 78, len(starts)
starts_set = {s[0] for s in starts}

cards = []
for idx, (i, kind, a, b, c) in enumerate(starts):
    end = len(lines)
    for j in range(i + 1, len(lines)):
        if j in starts_set or re.match(r"^#{2,3} ", lines[j]):
            end = j
            break
    sec = lines[i + 1:end]
    blocks, cur = [], []
    for l in sec:
        if l.strip() == "":
            if cur:
                blocks.append("\n".join(cur)); cur = []
        elif l.startswith("#### "):
            if cur:
                blocks.append("\n".join(cur)); cur = []
            blocks.append(l.strip())
        else:
            cur.append(l.strip())
    if cur:
        blocks.append("\n".join(cur))

    def findh(t):
        for k, x in enumerate(blocks):
            if x == t:
                return k
        return None

    hg = findh("#### 大体上的意义")
    hr = findh("#### 两性关系上的意义")
    revk = None
    for k, x in enumerate(blocks):
        if x.startswith("####"):
            continue
        if x.startswith("倒立"):
            revk = k
            break
    assert revk is not None, (kind, a, b)

    notes = []
    hi = hg if hg is not None else (hr if hr is not None else revk)
    image = "\n\n".join(blocks[:hi])
    if hg is not None:
        gen = "\n\n".join(blocks[hg + 1:(hr if hr is not None else revk)])
    elif hr is not None:
        gen = image  # 原书无「大体上的意义」小标题，正文即常规牌义
        image = ""
        notes.append("原文无「大体上的意义」小标题，牌面意象与常规牌义合并，本库将整段归入 upright_general、image_meaning 留空")
    else:
        gen = ""
    if hr is not None:
        rel = "\n\n".join(blocks[hr + 1:revk])
    else:
        rel = ""
        notes.append("原文无「两性关系上的意义」小节")
    rev = "\n\n".join(blocks[revk:])

    # 仅做机械清理：圣杯十逆位开头混入的「权杖十」
    if "倒立的圣杯十权杖十倒立时" in rev:
        rev = rev.replace("倒立的圣杯十权杖十倒立时", "倒立的圣杯十倒立时")
        notes.append("已删除逆位段开头误粘的「权杖十」二字（原文：倒立的圣杯十权杖十倒立时）")
    # 原书错字保留原样：因该、二感到 等，另见 README 已知原文讹字

    if kind == "major":
        num = a
        cn, en, extra = MAJOR_CANON[num]
        aliases = extra + ([b] if b != cn else [])
        aliases = sorted(set(aliases) - {cn})
        card = {
            "id": f"major_{num:02d}",
            "order": None,
            "arcana": "major",
            "arcana_cn": "大阿卡纳",
            "suit": None,
            "suit_cn": None,
            "element": None,
            "rank": str(num),
            "number": num,
            "name_cn": cn,
            "name_en": en,
            "original_name": f"{b}（{c}）",
            "aliases": aliases,
        }
    else:
        suit_en, suit_code, element = SUIT[a]
        rank_cn = b
        orig = rank_cn
        if rank_cn == "王牌":
            number = 1
            rank_code = "ace"
            en_rank = "Ace"
            cn_rank = "王牌"
            alias_ranks = ["Ace", "一", "首牌"]
        elif rank_cn in PIP_NUM:
            number = PIP_NUM[rank_cn]
            rank_code = f"{number:02d}"
            en_rank = PIP_EN[number]
            cn_rank = rank_cn
            alias_ranks = [str(number)]
        else:
            number = None
            en_rank, rank_code = COURT[rank_cn]
            cn_rank = {"侍卫": "侍从"}.get(rank_cn, rank_cn)
            alias_ranks = [rank_cn] if rank_cn != cn_rank else []
            if rank_cn == "皇后":
                alias_ranks += ["王后", "女皇"]
        suit_cn = "星币" if a == "五角星" else a
        name_cn = suit_cn + cn_rank
        name_en = f"{en_rank} of {suit_en}"
        # 别名一律带花色前缀，避免出现裸的「一」「女皇」「侍卫」
        al = {f"{suit_cn}{v}" for v in ([cn_rank] + alias_ranks)}
        if rank_cn == "王牌":
            al |= {f"{suit_cn}{x}" for x in ("Ace", "一", "首牌", "王牌")}
        elif rank_cn == "侍卫":
            al |= {f"{suit_cn}{x}" for x in ("侍卫", "侍从", "Page")}
        elif rank_cn == "骑士":
            al |= {f"{suit_cn}{x}" for x in ("骑士", "Knight")}
        elif rank_cn == "皇后":
            al |= {f"{suit_cn}{x}" for x in ("皇后", "王后", "女皇", "Queen")}
        elif rank_cn == "国王":
            al |= {f"{suit_cn}{x}" for x in ("国王", "King")}
        if a == "五角星":
            for prefix in ("五角星", "钱币"):
                al |= {f"{prefix}{v}" for v in ([cn_rank] + alias_ranks)}
                al.add(f"{prefix}{en_rank}")
                if rank_cn == "王牌":
                    al |= {f"{prefix}{x}" for x in ("Ace", "一", "首牌", "王牌")}
                elif rank_cn == "侍卫":
                    al |= {f"{prefix}{x}" for x in ("侍卫", "侍从", "Page")}
                elif rank_cn == "皇后":
                    al |= {f"{prefix}{x}" for x in ("皇后", "王后", "女皇", "Queen")}
            al.add(f"Pentacles {en_rank}")
        al.discard(name_cn)
        aliases = sorted(al)
        card = {
            "id": f"{suit_code}_{rank_code}",
            "order": None,
            "arcana": "minor",
            "arcana_cn": "小阿卡纳",
            "suit": suit_code,
            "suit_cn": suit_cn,
            "element": element,
            "rank": rank_code,
            "number": number,
            "name_cn": name_cn,
            "name_en": name_en,
            "original_name": a + orig,
            "aliases": aliases,
        }

    card.update({
        "image_meaning": image.strip(),
        "upright_general": gen.strip(),
        "upright_relationships": rel.strip(),
        "reversed": rev.strip(),
        "data_notes": "；".join(notes),
    })
    cards.append(card)

# 排序：大牌 0–21，再权杖/圣杯/宝剑/星币
suit_order = {None: 0, "wands": 1, "cups": 2, "swords": 3, "pentacles": 4}
rank_order = {"ace": 1, "page": 11, "knight": 12, "queen": 13, "king": 14}
def sortkey(c):
    if c["arcana"] == "major":
        return (0, 0, c["number"])
    r = c["rank"]
    rn = int(r) if r.isdigit() else rank_order[r]
    return (suit_order[c["suit"]], rn, 0)
cards.sort(key=sortkey)
for k, c in enumerate(cards, 1):
    c["order"] = k
    c["text_chars"] = sum(len(c[f]) for f in ("image_meaning", "upright_general", "upright_relationships", "reversed"))

# 字段顺序
FIELD_ORDER = ["order", "id", "arcana", "arcana_cn", "suit", "suit_cn", "element", "rank", "number",
               "name_cn", "name_en", "aliases", "original_name", "image_meaning",
               "upright_general", "upright_relationships", "reversed", "text_chars", "data_notes"]
cards = [{k: c[k] for k in FIELD_ORDER} for c in cards]

meta = {
    "title": "塔罗牌 78 张牌义查询库",
    "source_book": "《其实你已经很塔罗了》（It's Really You Already Know Tarot?）",
    "author": "Paul Fenton-Smith（保罗·芬顿-史密斯）",
    "source_file": SRC,
    "source_note": "据中华塔罗网 PDF 文字层提取的 Markdown 整理；只读源文件，未改动源文件",
    "generated_at": "2026-12-18",
    "card_count": len(cards),
    "license": "仅作个人学习、查询参考；原书著作权归作者及出版方所有，请勿公开再分发全文",
    "naming": "牌名统一为大陆通行译名（女祭司/皇后/倒吊人/星币/侍从），原名见 original_name 与 aliases",
    "fields": {
        "order": "1–78 排序号（大牌 0–21 在前，随后权杖、圣杯、宝剑、星币各 14 张）",
        "arcana": "major / minor",
        "suit": "wands / cups / swords / pentacles；大牌为 null",
        "element": "小牌元素：火/水/风/土；大牌为 null",
        "rank": "大牌为 0–21；小牌为 ace/02–10/page/knight/queen/king",
        "number": "大牌序号或小牌数字牌点数；宫廷牌为 null",
        "original_name": "原书用名（如 女教皇、五角星王牌、权杖侍卫）",
        "aliases": "可检索别名",
        "image_meaning": "牌面意象/象征描述",
        "upright_general": "大体上的意义（正位常规牌义）",
        "upright_relationships": "两性关系上的意义（正位）",
        "reversed": "倒立的牌（逆位牌义）",
        "data_notes": "整理时发现的数据缺口或清理说明",
    },
}

os.makedirs(BASE, exist_ok=True)
json_path = os.path.join(BASE, "tarot_78.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump({"meta": meta, "cards": cards}, f, ensure_ascii=False, indent=1)

csv_path = os.path.join(BASE, "tarot_78.csv")
csv_cols = ["order", "id", "arcana", "arcana_cn", "suit", "suit_cn", "element", "rank", "number",
            "name_cn", "name_en", "aliases", "original_name", "image_meaning",
            "upright_general", "upright_relationships", "reversed", "text_chars", "data_notes"]
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=csv_cols)
    w.writeheader()
    for c in cards:
        row = dict(c)
        row["aliases"] = "|".join(c["aliases"])
        w.writerow(row)

print("cards", len(cards), "json", os.path.getsize(json_path), "csv", os.path.getsize(csv_path))
for c in cards:
    if c["data_notes"]:
        print("NOTE", c["id"], c["name_cn"], c["data_notes"])
empty = [c["id"] for c in cards if not c["reversed"] or not c["upright_general"]]
print("empty fields:", empty)
print("total chars:", sum(c["text_chars"] for c in cards))
