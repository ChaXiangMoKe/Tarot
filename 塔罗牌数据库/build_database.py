# -*- coding: utf-8 -*-
"""合并生成最终查询库：Polly( dodowo 朵朵窝 ) 为主，两本参考书为辅。
输出：
  tarot_db.json   —— 嵌套结构（程序查询）
  tarot_db.csv    —— 扁平结构（Excel/WPS 打开，UTF-8 BOM）
  tarot_db.js     —— window.TAROT_DB，供离线 HTML 查询页加载
"""
import os, json, csv, re
from opencc import OpenCC

_T2S = OpenCC("t2s")
# OpenCC t2s 不会动「著」（简体里读 zhù 时仍用著），但台湾书里大量「著」是助词，应作「着」。
# 保留读 zhù 的词，其余「著」一律改「着」。
_ZHU_RE = re.compile("|".join([
    "著作", "著名", "显著", "著述", "土著", "名著", "卓著", "昭著", "编著", "原著",
    "著者", "著称", "著录", "巨著", "论著", "遗著", "译著", "专著",
]))


def fix_zhe(s):
    out, last = [], 0
    for m in _ZHU_RE.finditer(s):
        out.append(s[last:m.start()].replace("著", "着"))
        out.append(m.group(0))
        last = m.end()
    out.append(s[last:].replace("著", "着"))
    return "".join(out)


_JIE_RE = re.compile("慰藉|狼藉")   # 简体里仍读 jí / jiè 时保留「藉」，其余台湾用法（藉由/藉口/藉着/藉此…）作「借」


def fix_jie(s):
    out, last = [], 0
    for m in _JIE_RE.finditer(s):
        out.append(s[last:m.start()].replace("藉", "借"))
        out.append(m.group(0))
        last = m.end()
    out.append(s[last:].replace("藉", "借"))
    return "".join(out)


def to_simplified(obj):
    """递归把对象里的所有字符串做繁→简字形转换（OpenCC t2s + 助词「著→着」/「藉→借」，不改用词）。"""
    if isinstance(obj, str):
        return fix_jie(fix_zhe(_T2S.convert(obj)))
    if isinstance(obj, list):
        return [to_simplified(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_simplified(v) for k, v in obj.items()}
    return obj


BASE = os.path.dirname(os.path.abspath(__file__))
polly = json.load(open(os.path.join(BASE, "polly_cards.json"), encoding="utf-8"))
ref02 = {c["id"]: c for c in json.load(open(os.path.join(BASE, "tarot_78.json"), encoding="utf-8"))["cards"]}
ref01 = json.load(open(os.path.join(BASE, "ref01_sections.json"), encoding="utf-8"))
# ref03：《78度的智慧》（Rachel Pollack）扫描版全本 OCR（PP-OCRv5），78 段仍为繁体，稍后统一 to_simplified
ref03 = json.load(open(os.path.join(BASE, "78_sections.json"), encoding="utf-8"))
# 牌面图统一用 1909 版韦特塔罗（公有领域，Wikimedia Commons）；
# 旧的 Polly 手册裁图仍留在 card_images/ 备查，不再作为默认图源。
IMG_DIR = "card_images_rws"
img_idx = {r["id"]: r for r in json.load(open(os.path.join(BASE, IMG_DIR, "index.json"), encoding="utf-8"))}
IMAGE_SOURCE = "Rider-Waite-Smith 1909（Pamela Colman Smith 绘，公有领域；Wikimedia Commons）"

MAJOR_EN = {
    0: "The Fool", 1: "The Magician", 2: "The High Priestess", 3: "The Empress", 4: "The Emperor",
    5: "The Hierophant", 6: "The Lovers", 7: "The Chariot", 8: "Strength", 9: "The Hermit",
    10: "Wheel of Fortune", 11: "Justice", 12: "The Hanged Man", 13: "Death", 14: "Temperance",
    15: "The Devil", 16: "The Tower", 17: "The Star", 18: "The Moon", 19: "The Sun",
    20: "Judgement", 21: "The World",
}
MAJOR_ALIAS = {
    0: ["愚者"], 1: ["魔法师"], 2: ["女教皇"], 3: ["皇后"], 4: [], 5: ["教宗"], 6: ["恋人牌"],
    7: [], 8: [], 9: [], 10: [], 11: [], 12: ["悬吊者", "吊人"], 13: [], 14: [], 15: ["恶魔"],
    16: [], 17: [], 18: [], 19: [], 20: [], 21: [],
}
SUIT_META = {
    "wands": ("Wands", "权杖", "火"),
    "cups": ("Cups", "圣杯", "水"),
    "swords": ("Swords", "宝剑", "风"),
    "pentacles": ("Pentacles", "星币", "土"),
}
SUIT_ALIAS = {"wands": ["权杖"], "cups": ["圣杯"], "swords": ["宝剑"], "pentacles": ["星币", "五角星", "钱币"]}
RANK_CN = {"ace": "ACE"}
RANK_EN = {"ace": "Ace", "page": "Page", "knight": "Knight", "queen": "Queen", "king": "King"}
RANK_NUM = {"ace": 1}
NUM_EN = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"}
PIP_ALIAS = {1: ["一", "首牌", "Ace"], 2: ["2"], 3: ["3"], 4: ["4"], 5: ["5"], 6: ["6"], 7: ["7"], 8: ["8"], 9: ["9"], 10: ["10"]}
COURT_ALIAS = {
    "page": ["侍从", "侍卫", "Page"], "knight": ["骑士", "Knight"],
    "queen": ["女皇", "王后", "皇后", "Queen"], "king": ["国王", "King"],
}

cards = []
for order, pc in enumerate(polly, 1):
    cid = pc["id"]
    r2 = ref02[cid]
    r1 = ref01.get(cid, {})
    r3 = ref03.get(cid, {})
    if cid.startswith("major_"):
        num = int(cid.split("_")[1])
        name_cn = re.sub(r"^\d+[.。·]", "", pc["polly_title"])
        name_en = MAJOR_EN[num]
        aliases = sorted(set(MAJOR_ALIAS.get(num, []) + [name_en]) - {name_cn})
        ident = dict(arcana="major", arcana_cn="大阿卡纳", suit=None, suit_cn=None, element=None,
                     rank=str(num), number=num)
    else:
        suit_code, rank = cid.split("_")
        en_s, cn_s, elem = SUIT_META[suit_code]
        if rank == "ace":
            rk_cn, rk_en, number = "ACE", "Ace", 1
        elif rank.isdigit():
            n = int(rank)
            rk_cn, rk_en, number = str(n), NUM_EN[n], n
        else:
            rk_cn, rk_en, number = {"page": "侍从", "knight": "骑士", "queen": "女皇", "king": "国王"}[rank], RANK_EN[rank], None
        name_cn = pc["polly_title"]
        name_en = f"{rk_en} of {en_s}"
        # 中文别名：中文花色 × 中文阶位叫法（含 ACE→Ace/一/首牌）
        cn_variants = {rk_cn} | set(PIP_ALIAS.get(number, []))
        if rank in ("page", "knight", "queen", "king"):
            cn_variants |= {v for v in COURT_ALIAS[rank] if not v.isascii()}
        if rank == "ace":
            cn_variants |= {"ACE", "Ace", "一", "首牌", "王牌"}
        al = set()
        for sa in SUIT_ALIAS[suit_code]:
            for v in cn_variants:
                al.add(f"{sa}{v}")
        al.add(name_en)
        al.add(name_en.replace(" ", ""))
        if rk_en.lower().startswith("ace"):
            pass
        al.discard(name_cn)
        aliases = sorted(al)
        ident = dict(arcana="minor", arcana_cn="小阿卡纳", suit=suit_code, suit_cn=cn_s, element=elem,
                     rank=rank, number=number)

    notes = []
    if cid == "pentacles_page":
        notes.append("Polly 逆位首行「逆位：代表…」因粉色字被 OCR 漏识，已放大原图核实后人工补入")
    if r2.get("data_notes"):
        notes.append("ref02：" + r2["data_notes"])
    if r1.get("partial"):
        notes.append("ref01：原书该条目标注「（部分）」，文本不完整")
    if not r3.get("text"):
        notes.append("ref03：该书此牌缺文本")

    card = {
        "order": order,
        "id": cid,
        **ident,
        "name_cn": name_cn,
        "name_en": name_en,
        "polly_title": pc["polly_title"],
        "aliases": aliases,
        "image": IMG_DIR + "/" + os.path.basename(img_idx[cid]["out"]),
        "image_source": IMAGE_SOURCE,
        "image_wide": False,
        "polly": {
            "source": "dodowo 朵朵窝《Polly的奇幻世界塔罗牌·用户手册》",
            "keywords": pc["keywords"],
            "image_meaning": pc["intro"],
            "upright": pc["upright"],
            "reversed": pc["reversed"],
            "text_chars": len(pc["keywords"]) + len(pc["intro"]) + len(pc["upright"]) + len(pc["reversed"]),
        },
        "ref02": {
            "source": "《其实你已经很塔罗了》（Paul Fenton-Smith）",
            "name_original": r2["original_name"],
            "image_meaning": r2["image_meaning"],
            "upright_general": r2["upright_general"],
            "upright_relationships": r2["upright_relationships"],
            "reversed": r2["reversed"],
            "text_chars": r2["text_chars"],
            "data_notes": r2["data_notes"],
        },
        "ref01": {
            "source": "《塔罗葵花宝典》（向日葵，简体文字版）",
            "title": r1.get("title", ""),
            "text": r1.get("text", ""),
            "partial": bool(r1.get("partial", False)),
        },
        "ref03": {
            "source": "《78度的智慧》（Rachel Pollack，扫描版 OCR 繁体转简体）",
            "title": r3.get("title", ""),
            "title_en": r3.get("title_en", ""),
            "chapter": r3.get("chapter", ""),
            "page": str(r3.get("page", "") or ""),
            "text": r3.get("text", ""),
        },
        "data_notes": "；".join(notes),
    }
    cards.append(card)

# 完整性检查
assert len(cards) == 78 and len({c["id"] for c in cards}) == 78
for c in cards:
    assert c["polly"]["upright"] and c["polly"]["reversed"], c["id"]
    assert c["ref02"]["upright_general"], c["id"]
    assert c["ref01"]["text"], c["id"]
    assert c["ref03"]["text"], c["id"]
    if c["arcana"] == "minor":
        assert not c["polly"]["keywords"] and not c["polly"]["image_meaning"]

meta = {
    "title": "Polly的奇幻世界塔罗牌 · 78 张牌义综合查询库",
    "primary_source": {
        "name": "Polly的奇幻世界塔罗牌·用户手册（dodowo 朵朵窝）",
        "url": "https://www.idodowo.com/newsinfo/8494495.html",
        "date": "2025-07-02",
        "note": "原页为图片长文，本库文本经 RapidOCR 识别 + 规则切分；个别形近字可能残留 OCR 误差，引用前可对照 PDF。",
    },
    "aux_sources": [
        {"key": "ref02", "name": "《其实你已经很塔罗了》", "author": "Paul Fenton-Smith", "note": "文字层提取，78 张全；20 审判缺两性小节，权杖三/圣杯三缺「大体上的意义」标题（已归入 upright_general）。"},
        {"key": "ref01", "name": "《塔罗葵花宝典》", "author": "向日葵", "note": "简体文字版（101 页），78 张全，无「（部分）」节选；ref01.text 为整段，未拆分正逆位（正文内含「牌面描述 / 正位 / 逆位 / 占星」等小标题）。"},
        {"key": "ref03", "name": "《78度的智慧》", "author": "Rachel Pollack", "note": "中文珍藏版扫描版（422 页）全本 OCR，中文经 OpenCC t2s 统一转为简体；原书此牌按章节排布，按牌名逐段切分（章名与起始页码见 ref03.chapter / ref03.page）；扫描识别可能有形近字，引用前可对照原书。"},
    ],
    "generated_at": "2026-12-20",
    "card_count": 78,
    "field_guide": {
        "name_cn": "主名（dodowo 手册用名：女皇/倒吊人/权杖女皇/星币ACE…）",
        "aliases": "其他书与常见译名（女教皇/皇后/悬吊者/星币皇后/五角星…）",
        "polly": "主数据：keywords 关键词(仅大牌)、image_meaning 牌面意象(仅大牌)、upright 正位、reversed 逆位",
        "ref02": "辅助：image_meaning 牌面意象、upright_general 大体意义、upright_relationships 两性关系、reversed 逆位",
        "ref01": "辅助：text 为原书整段（简体，含牌面/正逆位/占星实例），partial=true 表示原书即标注节选",
        "ref03": "辅助：《78度的智慧》对应牌的整段（简体转写，章节与起始页码见 chapter/page）；扫描版 OCR，个别形近字可能残留误差",
        "script": "全库文本统一为简体中文；ref01 整段与 ref02/polly 中偶见的繁体用字均经 OpenCC t2s 字形转换，作助词的繁体字另转为「着」「借」，保留著作/著名/显著等 zhù 读音词及「慰藉」等固定写法，未改写台湾用语或专名。",
        "image": "牌面插画：1909 版韦特塔罗（Rider-Waite-Smith，公有领域，Wikimedia Commons 400px 缩图），相对 tarot_db.json 所在目录的路径；image_source 为图源说明；image_wide 恒为 false（单幅牌面）",
    },
    "license": "仅供个人学习、查询参考；Polly 手册版权归 dodowo 朵朵窝所有，三本参考书版权归各自作者/出版方，请勿公开再分发全文。",
}

out = to_simplified({"meta": meta, "cards": cards})
meta, cards = out["meta"], out["cards"]
with open(os.path.join(BASE, "tarot_db.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
with open(os.path.join(BASE, "tarot_db.js"), "w", encoding="utf-8") as f:
    f.write("window.TAROT_DB = " + json.dumps(out, ensure_ascii=False) + ";")

cols = ["order", "id", "name_cn", "name_en", "polly_title", "aliases", "arcana", "suit", "suit_cn", "element",
        "rank", "number", "polly_keywords", "polly_image", "polly_upright", "polly_reversed",
        "ref02_name", "ref02_image", "ref02_upright_general", "ref02_upright_relationships", "ref02_reversed",
        "ref01_title", "ref01_text", "ref01_partial", "ref03_title", "ref03_label", "ref03_chapter", "ref03_page", "ref03_text", "data_notes", "image", "image_source"]
with open(os.path.join(BASE, "tarot_db.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for c in cards:
        w.writerow({
            "order": c["order"], "id": c["id"], "name_cn": c["name_cn"], "name_en": c["name_en"],
            "polly_title": c["polly_title"], "aliases": "|".join(c["aliases"]),
            "arcana": c["arcana"], "suit": c["suit"] or "", "suit_cn": c["suit_cn"] or "",
            "element": c["element"] or "", "rank": c["rank"], "number": "" if c["number"] is None else c["number"],
            "polly_keywords": c["polly"]["keywords"], "polly_image": c["polly"]["image_meaning"],
            "polly_upright": c["polly"]["upright"], "polly_reversed": c["polly"]["reversed"],
            "ref02_name": c["ref02"]["name_original"], "ref02_image": c["ref02"]["image_meaning"],
            "ref02_upright_general": c["ref02"]["upright_general"],
            "ref02_upright_relationships": c["ref02"]["upright_relationships"],
            "ref02_reversed": c["ref02"]["reversed"],
            "ref01_title": c["ref01"]["title"], "ref01_text": c["ref01"]["text"],
            "ref01_partial": "true" if c["ref01"]["partial"] else "",
            "ref03_title": c["ref03"]["title"], "ref03_label": (c["ref03"]["title_en"] + " " + c["ref03"]["title"]).strip(),
            "ref03_chapter": c["ref03"]["chapter"], "ref03_page": c["ref03"]["page"], "ref03_text": c["ref03"]["text"],
            "data_notes": c["data_notes"],
            "image": c["image"], "image_source": c["image_source"],
        })

print("JSON", os.path.getsize(os.path.join(BASE, "tarot_db.json")))
print("CSV", os.path.getsize(os.path.join(BASE, "tarot_db.csv")))
print("JS", os.path.getsize(os.path.join(BASE, "tarot_db.js")))
print("primary chars", sum(c["polly"]["text_chars"] for c in cards))
print("cards with notes", sum(1 for c in cards if c["data_notes"]))
for c in cards[:2] + cards[25:27]:
    print(c["id"], c["name_cn"], c["aliases"][:5])
print("OK")
