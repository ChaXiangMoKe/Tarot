# -*- coding: utf-8 -*-
"""从 Wikimedia Commons 下载 78 张 1909 版韦特塔罗（Rider-Waite-Smith）牌面图。

产出：card_images_rws/<order>_<id>.jpg + card_images_rws/index.json
  index.json 结构与 card_images/index.json 兼容（id / out / size），
  另加 source（Commons 文件名）与 license（公有领域）字段。

说明：Pamela Colman Smith 绘，1909 年出版，在美国属公有领域。
下载走本机代理（默认 http://127.0.0.1:7897，可用环境变量 HTTPS_PROXY 覆盖）。
"""
import os, sys, io, json, time, urllib.request, urllib.parse

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE, "card_images_rws")
PROXY = os.environ.get("RWS_PROXY") or "http://127.0.0.1:7897"
WIDTH = 400

MAJOR = [
    "RWS_Tarot_00_Fool.jpg",
    "RWS_Tarot_01_Magician.jpg",
    "RWS_Tarot_02_High_Priestess.jpg",
    "RWS_Tarot_03_Empress.jpg",
    "RWS_Tarot_04_Emperor.jpg",
    "RWS_Tarot_05_Hierophant.jpg",
    "RWS_Tarot_06_Lovers.jpg",
    "RWS_Tarot_07_Chariot.jpg",
    "RWS_Tarot_08_Strength.jpg",
    "RWS_Tarot_09_Hermit.jpg",
    "RWS_Tarot_10_Wheel_of_Fortune.jpg",
    "RWS_Tarot_11_Justice.jpg",
    "RWS_Tarot_12_Hanged_Man.jpg",
    "RWS_Tarot_13_Death.jpg",
    "RWS_Tarot_14_Temperance.jpg",
    "RWS_Tarot_15_Devil.jpg",
    "RWS_Tarot_16_Tower.jpg",
    "RWS_Tarot_17_Star.jpg",
    "RWS_Tarot_18_Moon.jpg",
    "RWS_Tarot_19_Sun.jpg",
    "RWS_Tarot_20_Judgement.jpg",
    "RWS_Tarot_21_World.jpg",
]
COURTS = ["page", "knight", "queen", "king"]


def commons_name(card):
    """卡 id -> Commons 文件名。"""
    cid = card["id"]
    if card["arcana"] == "major":
        return MAJOR[card["number"]]
    prefix = {"wands": "Wands", "cups": "Cups", "swords": "Swords", "pentacles": "Pents"}[card["suit"]]
    rank = card["rank"]
    if rank == "ace":
        n = 1
    elif rank.isdigit():
        n = int(rank)
    elif rank in COURTS:
        n = 11 + COURTS.index(rank)
    else:
        raise ValueError(rank)
    return "%s%02d.jpg" % (prefix, n)


def fetch(url, tries=4):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "TarotStudyDB/1.0 (personal offline study; contact: local)",
                "Accept": "image/jpeg,image/*;q=0.9,*/*;q=0.5",
            })
            with opener.open(req, timeout=40) as r:
                return r.read(), r.headers.get("Content-Type", ""), r.geturl()
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("download failed %s: %r" % (url, last))


def main():
    from PIL import Image
    db = json.load(open(os.path.join(BASE, "tarot_db.json"), encoding="utf-8"))
    os.makedirs(OUT_DIR, exist_ok=True)
    idx_path = os.path.join(OUT_DIR, "index.json")
    old = {}
    if os.path.exists(idx_path):
        old = {r["id"]: r for r in json.load(open(idx_path, encoding="utf-8"))}
    index, failed = [], []
    for c in db["cards"]:
        name = commons_name(c)
        out = os.path.join(OUT_DIR, os.path.basename(c["image"]))
        if c["id"] in old and os.path.exists(old[c["id"]]["out"]) and old[c["id"]].get("source") == name:
            index.append(old[c["id"]])
            print("skip", c["id"], name)
            continue
        url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=%d" % WIDTH
        try:
            raw, ctype, final = fetch(url)
            im = Image.open(io.BytesIO(raw))
            im.load()
            if im.mode != "RGB":
                im = im.convert("RGB")
            # 统一宽度 400（保留比例），质量 88 重新编码，避免源文件过大
            if im.width > WIDTH:
                im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=88, optimize=True)
            data = buf.getvalue()
            open(out, "wb").write(data)
            rec = {
                "id": c["id"], "order": c["order"], "name": name,
                "source": name, "out": out, "size": [im.width, im.height],
                "bytes": len(data), "url": final,
            }
            index.append(rec)
            print("ok  ", c["id"], name, im.size, len(data))
        except Exception as e:
            failed.append((c["id"], name, repr(e)))
            print("FAIL", c["id"], name, repr(e))
    json.dump(index, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("downloaded %d / %d, failed %d" % (len(index), len(db["cards"]), len(failed)))
    if failed:
        for f in failed:
            print("  FAILED", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
