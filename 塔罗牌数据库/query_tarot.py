# -*- coding: utf-8 -*-
"""78 张塔罗牌义查询（以 dodowo 朵朵窝 Polly 手册为主，两本参考书为辅）。
用法：
  python query_tarot.py 愚人
  python query_tarot.py 女皇
  python query_tarot.py 星币皇后            # 别名命中「星币女皇」
  python query_tarot.py --suit 宝剑 --rank 侍从
  python query_tarot.py --arcana major --list
  python query_tarot.py --search 承诺       # 全文检索
  python query_tarot.py 权杖2 --only polly  # 只看某一套来源：polly / ref02 / ref01 / ref03
  python query_tarot.py 权杖2 --source ref  # 只看三本参考书（不含朵朵窝）
  python query_tarot.py --json 愚人
  python query_tarot.py 愚人 --image           # 附上牌面图绝对路径

脚本可同时从「项目数据库目录」或「技能 scripts/ 目录」运行：
  tarot_db.json 优先取脚本同级，其次取 ../assets/tarot_db.json。
"""
import os, sys, io, json, argparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH, ASSET_DIR = None, None
for _cand in (os.path.join(BASE, "tarot_db.json"), os.path.join(BASE, "..", "assets", "tarot_db.json")):
    if os.path.isfile(_cand):
        DB_PATH = os.path.abspath(_cand)
        ASSET_DIR = os.path.dirname(DB_PATH)
        break
if not DB_PATH:
    sys.exit("找不到 tarot_db.json（应在脚本同级或 ../assets/ 下）")
DB = json.load(open(DB_PATH, encoding="utf-8"))
CARDS = DB["cards"]

SUIT_MAP = {"权杖": "wands", "圣杯": "cups", "宝剑": "swords", "星币": "pentacles", "五角星": "pentacles", "钱币": "pentacles",
            "wands": "wands", "cups": "cups", "swords": "swords", "pentacles": "pentacles"}
RANK_MAP = {"王牌": "ace", "ace": "ace", "a": "ace", "侍从": "page", "侍卫": "page", "page": "page",
            "骑士": "knight", "knight": "knight", "女皇": "queen", "王后": "queen", "皇后": "queen",
            "queen": "queen", "国王": "king", "king": "king"}


def norm(s):
    return s.strip().lower().replace(" ", "").replace("·", "").replace("•", "")


def match_name(card, q):
    q = norm(q)
    cands = [card["name_cn"], card["name_en"], card["id"], card.get("polly_title", "")] + card["aliases"]
    for c in cands:
        c = norm(c)
        if q == c or q in c:
            return True
    return False


def all_text(card):
    p, r2, r1 = card["polly"], card["ref02"], card["ref01"]
    r3 = card.get("ref03") or {}
    return "\n".join([card["name_cn"], card["name_en"], " ".join(card["aliases"]),
                      p["keywords"], p["image_meaning"], p["upright"], p["reversed"],
                      r2["image_meaning"], r2["upright_general"], r2["upright_relationships"], r2["reversed"],
                      r1["text"], r3.get("text", "")])


def all_text_ref(card):
    r2, r1 = card["ref02"], card["ref01"]
    r3 = card.get("ref03") or {}
    return "\n".join([card["name_cn"], card["name_en"], " ".join(card["aliases"]),
                      r2["image_meaning"], r2["upright_general"], r2["upright_relationships"], r2["reversed"],
                      r1["text"], r3.get("text", "")])


def print_card(card, only=None, include_polly=True, show_image=False):
    print("=" * 72)
    print(f"{card['order']:>2}. {card['name_cn']}  {card['name_en']}  [{card['id']}]")
    meta = ["大阿卡纳"] if card["arcana"] == "major" else [
        f"小阿卡纳·{card['suit_cn']}（{card['element']}）", f"阶位：{card['rank']}"]
    print(" / ".join(meta))
    if card["aliases"]:
        print("别名：" + " | ".join(card["aliases"]))
    if show_image:
        img = os.path.join(ASSET_DIR, card["image"]) if card.get("image") else ""
        print("牌面图：" + (os.path.abspath(img) if img and os.path.exists(img) else "（缺图）"))
    p = card["polly"]
    if include_polly and (not only or only == "polly"):
        print("\n──── 主数据 · dodowo《Polly的奇幻世界塔罗牌·用户手册》────")
        if p["keywords"]:
            print("【关键词】" + p["keywords"].replace("关键词：", "", 1).replace("关键词:", "", 1))
        if p["image_meaning"]:
            print("【牌面意象】" + p["image_meaning"])
        print("【正位】" + p["upright"])
        print("【逆位】" + p["reversed"])
    if not only or only == "ref02":
        r2 = card["ref02"]
        print("\n──── 辅助 · 《其实你已经很塔罗了》────")
        if r2["image_meaning"]:
            print("【牌面意象】" + r2["image_meaning"])
        print("【大体上的意义】" + (r2["upright_general"] or "（原书无）"))
        print("【两性关系上的意义】" + (r2["upright_relationships"] or "（原书缺此小节）"))
        print("【倒立的牌】" + r2["reversed"])
    if not only or only == "ref01":
        r1 = card["ref01"]
        print("\n──── 辅助 · 《塔罗葵花宝典》" + ("（原书标注：部分）" if r1["partial"] else "") + " ────")
        print(r1["text"])
    if not only or only == "ref03":
        r3 = card.get("ref03") or {}
        if r3.get("text"):
            loc = " · ".join(x for x in (r3.get("chapter", ""), ("p." + str(r3["page"])) if r3.get("page") else "") if x)
            print("\n──── 辅助 · 《78度的智慧》" + (f"（{loc}）" if loc else "") + " ────")
            print(r3["text"])
        elif only == "ref03":
            print("\n──── 辅助 · 《78度的智慧》────\n（本库未收此牌）")
    if card["data_notes"]:
        print("\n[数据备注] " + card["data_notes"])
    print()


def main():
    ap = argparse.ArgumentParser(description="塔罗牌 78 张综合牌义查询（主：dodowo Polly 手册）")
    ap.add_argument("name", nargs="?", help="牌名 / 别名 / 英文名 / ID")
    ap.add_argument("--suit", help="权杖/圣杯/宝剑/星币")
    ap.add_argument("--rank", help="ACE/2-10/侍从/骑士/女皇/国王")
    ap.add_argument("--arcana", choices=["major", "minor"])
    ap.add_argument("--search", help="全文关键词检索（四套文本）")
    ap.add_argument("--only", choices=["polly", "ref02", "ref01", "ref03"], help="只输出某一套来源")
    ap.add_argument("--source", choices=["all", "ref"], default="all",
                    help="all=四套来源（默认）；ref=只用三本参考书（不含朵朵窝）")
    ap.add_argument("--list", action="store_true", help="只列出匹配牌名")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    ap.add_argument("--image", action="store_true", help="文字输出时附牌面图绝对路径")
    a = ap.parse_args()
    if a.source == "ref" and a.only == "polly":
        print("--source ref 为参考资料版，不含朵朵窝（polly）主数据。")
        return

    res = CARDS
    if a.name:
        res = [c for c in res if match_name(c, a.name)]
    if a.suit:
        code = SUIT_MAP.get(a.suit.strip().lower(), a.suit.strip().lower())
        res = [c for c in res if c["suit"] == code]
    if a.rank:
        code = RANK_MAP.get(a.rank.strip().lower()) or (f"{int(a.rank):02d}" if a.rank.strip().isdigit() else a.rank.strip().lower())
        res = [c for c in res if c["rank"] == code]
    if a.arcana:
        res = [c for c in res if c["arcana"] == a.arcana]
    if a.search:
        res = [c for c in res if a.search in (all_text_ref(c) if a.source == "ref" else all_text(c))]

    if a.json:
        out_cards = [{k: v for k, v in c.items() if k != "polly"} for c in res] if a.source == "ref" else res
        print(json.dumps(out_cards, ensure_ascii=False, indent=1))
    elif a.list or (not a.name and not a.search and not a.rank and not a.suit and not a.arcana):
        for c in res:
            print(f"{c['order']:>2}. {c['name_cn']:<6} {c['name_en']:<24} {c['id']}")
    elif not res:
        print("未找到匹配的牌。")
    else:
        for c in res:
            print_card(c, a.only, include_polly=(a.source != "ref"), show_image=a.image)


if __name__ == "__main__":
    main()
