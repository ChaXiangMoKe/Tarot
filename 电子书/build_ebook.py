# -*- coding: utf-8 -*-
"""塔罗系统学习 · 电子书构建脚本

输入：D:/塔罗牌/电子书/text/*.md（章节正文）、cards/*.py（78 张牌结构化条目）
输出：D:/塔罗牌/塔罗系统学习.epub（Kobo 可用 EPUB 2.0）
      D:/塔罗牌/塔罗系统学习.html（单文件离线版，牌面图 base64 内嵌）

遵循 D:/book/电子书生成手册.md 的硬约束：
  - mimetype 首个条目且 STORED；container -> OPF -> NCX 可解析
  - Kobo 正文样式（Serif 字体栈、行高 1.75、段首缩进 2em、!important）
  - 封面 1264x1680（3:4，Libra Colour 原生）
用法：python build_ebook.py [--no-html]
"""
import base64
import html
import importlib
import io
import os
import re
import sys
import time
import zipfile

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = r"D:/塔罗牌/电子书"
DBDIR = r"D:/塔罗牌/塔罗牌数据库"
OUT_EPUB = r"D:/塔罗牌/塔罗系统学习.epub"
OUT_HTML = r"D:/塔罗牌/塔罗系统学习.html"

BOOK_TITLE = "塔罗系统学习"
BOOK_SUB = "从 78 张牌面到一次完整解读"
BOOK_AUTHOR = "阿墨 编"
DATE = "2026-12-20"

sys.path.insert(0, os.path.join(ROOT, "cards"))

FONT_KAI = r"C:/Windows/Fonts/STKAITI.TTF"
FONT_SONG = r"C:/Windows/Fonts/simsun.ttc"
FONT_YH = r"C:/Windows/Fonts/msyh.ttc"
FONT_YHB = r"C:/Windows/Fonts/msyhbd.ttc"


def esc(s):
    return html.escape(s, quote=False)


# ------------------------------------------------------------------ markdown 子集
def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def md_to_html(md):
    """支持：# 标题由调用方处理；## / ### / #### 小标题；> 引文；- 列表；--- 分隔线；段落；**粗体**"""
    lines = md.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", ln)
        if m:
            lvl = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2).strip()), lvl))
            i += 1
            continue
        if ln.strip() == "---":
            out.append("<hr/>")
            i += 1
            continue
        if ln.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i][1:].strip())
                i += 1
            txt = "\n".join(buf)
            cls = ' class="note"' if txt.startswith("!") else ""
            txt = txt.lstrip("!")
            paras = [p.strip() for p in txt.split("\n\n") if p.strip()]
            inner = "".join("<p>%s</p>" % inline(p.replace("\n", "")) for p in paras)
            out.append("<blockquote%s>%s</blockquote>" % (cls, inner))
            continue
        if re.match(r"^[-*]\s+", ln):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i]):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(x) for x in items))
            continue
        # 段落：连续非空行合并
        buf = [ln.strip()]
        i += 1
        while i < n and lines[i].strip() and not re.match(r"^(#{2,4})\s+|^>|^[-*]\s+|^---\s*$", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline("".join(buf)))
    return "\n".join(out)


def split_md_chapters(text):
    """按一级标题 # 拆章 -> [(title, body_md)]"""
    parts = re.split(r"(?m)^# (.+)$", text)
    res = []
    for k in range(1, len(parts), 2):
        res.append((parts[k].strip(), parts[k + 1].strip()))
    return res


def paras(md):
    return "".join("<p>%s</p>" % inline(p) for p in [x.strip().replace("\n", "") for x in md.split("\n\n")] if p)


# ------------------------------------------------------------------ 数据装载
def load_cards():
    db = __import__("json").load(open(os.path.join(DBDIR, "tarot_db.json"), encoding="utf-8"))
    img = {c["id"]: c["image"] for c in db["cards"]}
    mods = ["major_a", "major_b", "major_c", "wands", "cups", "swords", "pentacles"]
    cards = []
    suits = {}
    for m in mods:
        mod = importlib.import_module(m)
        importlib.reload(mod)
        if m.startswith("major"):
            for c in mod.CARDS:
                cards.append(c)
        else:
            suits[mod.SUIT] = mod
            for c in mod.CARDS:
                c["_suit"] = mod.SUIT
                cards.append(c)
    try:
        import extra as _extra
        importlib.reload(_extra)
        for c in cards:
            if c["id"] in _extra.EXTRA:
                c["more"] = _extra.EXTRA[c["id"]]
    except ImportError:
        pass
    ids = [c["id"] for c in cards]
    assert len(ids) == 78 and len(set(ids)) == 78, "卡片数 %d 唯一 %d" % (len(ids), len(set(ids)))
    missing = [i for i in ids if i not in img]
    assert not missing, missing
    for c in cards:
        c["image"] = img[c["id"]]
    return cards, suits


# ------------------------------------------------------------------ 页面片段
def card_body(c, idx):
    h = ['<div class="chapter">']
    if c["id"].startswith("major_"):
        h.append('<p class="kicker">大阿卡纳 · %s</p>' % esc(c["num"]))
    else:
        h.append('<p class="kicker">%s</p>' % esc(c.get("kicker", "")))
    h.append('<h1 class="cardtitle">%s<span class="en">%s</span></h1>' % (esc(c["cn"]), esc(c["en"])))
    h.append('<div class="cardimg"><img src="../images/card_%s.jpg" alt="%s 韦特塔罗牌面"/></div>' % (c["id"], esc(c["cn"])))
    h.append('<p class="kwline"><span class="kwtag">关键词</span>　%s</p>' % esc(c["kw"]))
    for key, label in (("face", "牌面"), ("core", "核心含义"), ("up", "正位"), ("rev", "逆位"), ("link", "关联与对照"), ("more", "实战笔记")):
        val = (c.get(key) or "").strip()
        if not val:
            continue
        h.append('<h3 class="s">%s</h3>' % label)
        for p in [x.strip().replace("\n", "") for x in val.split("\n\n")]:
            if p:
                h.append("<p>%s</p>" % inline(p))
    h.append("</div>")
    return "\n".join(h)


def part_body(title, sub=""):
    h = ['<div class="partpage">', '<p class="ptitle">%s</p>' % esc(title)]
    if sub:
        h.append('<p class="psub">%s</p>' % esc(sub))
    h.append("</div>")
    return "\n".join(h)


# ------------------------------------------------------------------ 结构装配
def build_structure(cards, suits):
    """返回 (pages, nav, part_list)
       pages: list of dict(key, file, title, body, kind)
       nav:   list of (level, label, href)
    """
    pages = []
    nav = []
    parts = []

    def add(href, title, body, kind="md", anchor=None):
        pages.append(dict(href=href, title=title, body=body, kind=kind))
        return href

    text_dir = os.path.join(ROOT, "text")
    seq = 0

    def next_href(prefix):
        nonlocal seq
        seq += 1
        return "text/%s%03d.xhtml" % (prefix, seq)

    PLAN = [
        ("front", "", [("md", "00_intro.md")]),
        ("p1", "第一部　认识塔罗", [("md", "01_what_is_tarot.md")]),
        ("p2", "第二部　体系骨架", [("md", "02_skeleton.md")]),
        ("p3", "第三部　大阿卡纳：二十二段旅程", [("md", "03_major_intro.md"), ("major",)]),
        ("p4", "第四部　小阿卡纳：四种元素的生活", [("suit", "wands"), ("suit", "cups"), ("suit", "swords"), ("suit", "pentacles")]),
        ("p5", "第五部　逆位：把牌倒过来读", [("md", "05_reversed.md")]),
        ("p6", "第六部　从抽牌到解读", [("md", "06_reading.md")]),
        ("p7", "第七部　进阶：象征、占星与修习", [("md", "07_advanced.md")]),
        ("p8", "第八部　精进：辨析、案例与日课", [("md", "09_more1.md"), ("md", "09_more2.md"), ("md", "10_trouble.md"), ("md", "11_scenes.md")]),
        ("apx", "附录", [("md", "08_appendix.md"), ("quickref",)]),
    ]

    major_cards = [c for c in cards if c["id"].startswith("major_")]
    for key, ptitle, items in PLAN:
        pt = dict(key=key, title=ptitle, start=len(nav))
        if ptitle:
            href = next_href("p")
            parts.append(href)
            add(href, ptitle, part_body(ptitle), kind="part")
            nav.append((1, ptitle, href))
        for it in items:
            if it[0] == "md":
                raw = open(os.path.join(text_dir, it[1]), encoding="utf-8").read()
                for ct, cb in split_md_chapters(raw):
                    href = next_href("c")
                    body = '<div class="chapter"><h1 class="ch">%s</h1>\n%s</div>' % (esc(ct), md_to_html(cb))
                    add(href, ct, body)
                    nav.append((2 if ptitle else 1, ct, href))
            elif it[0] == "major":
                for c in major_cards:
                    href = next_href("m")
                    add(href, c["cn"], card_body(c, 0), kind="card")
                    nav.append((2, "%s %s" % (c["num"], c["cn"]), href))
            elif it[0] == "suit":
                s = suits[it[1]]
                href = next_href("s")
                body = '<div class="chapter"><p class="kicker">小阿卡纳 · 花色总论</p><h1 class="ch">%s</h1><p class="suben">%s</p>\n%s</div>' % (
                    esc(s.TITLE), esc(s.EN), md_to_html(s.INTRO))
                add(href, s.TITLE, body, kind="suit")
                nav.append((2, s.TITLE, href))
                for c in s.CARDS:
                    href = next_href("m")
                    add(href, c["cn"], card_body(c, 0), kind="card")
                    nav.append((3, c["cn"], href))
            elif it[0] == "quickref":
                href = next_href("q")
                add(href, "78 张牌速查表", quickref_body(cards), kind="ref")
                nav.append((2, "78 张牌速查表", href))
    return pages, nav


def quickref_body(cards):
    """速查表：按大牌 / 四花色 分组，每张：名 + 关键词"""
    h = ['<div class="chapter"><h1 class="ch">78 张牌速查表</h1>', '<p class="lead">考前看一眼用。每张牌只留一组关键词与一句话定位，完整内容回到对应章节查。</p>']
    h.append('<h2>大阿卡纳</h2>')
    h.append('<div class="qlist">')
    for c in cards[:22]:
        h.append('<p class="qitem"><b>%s %s</b>　%s</p>' % (esc(c["num"]), esc(c["cn"]), esc(c["kw"])))
    h.append("</div>")
    for title, rng in (("权杖（火）", "wands"), ("圣杯（水）", "cups"), ("宝剑（风）", "swords"), ("星币（土）", "pentacles")):
        h.append("<h2>%s</h2>" % title)
        h.append('<div class="qlist">')
        for c in cards:
            if c["id"].startswith(rng + "_"):
                label = c["cn"].replace(rng.title(), "")
                h.append('<p class="qitem"><b>%s</b>　%s</p>' % (esc(c["cn"]), esc(c["kw"])))
        h.append("</div>")
    h.append("</div>")
    return "\n".join(h)


# ------------------------------------------------------------------ 封面
def make_cover(card_img_path):
    W, H = 1264, 1680
    top = (18, 22, 44)
    bot = (34, 26, 58)
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=(int(top[0] + (bot[0] - top[0]) * t),
                                       int(top[1] + (bot[1] - top[1]) * t),
                                       int(top[2] + (bot[2] - top[2]) * t)))
    # 星点（固定种子）
    import random
    rnd = random.Random(78)
    for _ in range(190):
        x = rnd.randint(40, W - 40)
        y = rnd.randint(40, H - 40)
        if 470 < x < 800 and 480 < y < 1200:
            continue
        r = rnd.choice([1, 1, 1, 2, 2, 3])
        c = rnd.randint(150, 235)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.86)))
    # 边框
    gold = (200, 168, 106)
    d.rectangle([58, 58, W - 58, H - 58], outline=gold, width=5)
    d.rectangle([78, 78, W - 78, H - 78], outline=(140, 118, 76), width=2)

    # 顶部：书名
    f_title = ImageFont.truetype(FONT_KAI, 176)
    title = BOOK_TITLE
    d.text((W / 2, 235), title, font=f_title, fill=(243, 232, 205), anchor="mm", stroke_width=3, stroke_fill=(243, 232, 205))
    f_sub = ImageFont.truetype(FONT_YH, 50)
    d.text((W / 2, 392), BOOK_SUB, font=f_sub, fill=(206, 186, 142), anchor="mm")
    # 分隔装饰
    d.line([W / 2 - 150, 448, W / 2 - 18, 448], fill=gold, width=2)
    d.line([W / 2 + 18, 448, W / 2 + 150, 448], fill=gold, width=2)
    d.polygon([(W / 2, 438), (W / 2 + 10, 448), (W / 2, 458), (W / 2 - 10, 448)], fill=gold)

    # 中央牌面：星星（17）
    im = Image.open(card_img_path).convert("RGB")
    ch = 760
    cw = int(im.size[0] * ch / im.size[1])
    cx, cy = W // 2, 860
    x0, y0 = cx - cw // 2, cy - ch // 2
    # 阴影
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([x0 + 14, y0 + 16, x0 + cw + 14, y0 + ch + 16], fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB")
    d = ImageDraw.Draw(img)
    img.paste(im.resize((cw, ch), Image.LANCZOS), (x0, y0))
    d.rectangle([x0 - 7, y0 - 7, x0 + cw + 7, y0 + ch + 7], outline=gold, width=4)
    d.rectangle([x0 - 16, y0 - 16, x0 + cw + 16, y0 + ch + 16], outline=(120, 100, 64), width=2)

    # 底部：作者 / 说明
    d.line([W / 2 - 150, 1350, W / 2 + 150, 1350], fill=gold, width=2)
    d.text((W / 2, 1430), BOOK_AUTHOR, font=ImageFont.truetype(FONT_YH, 54), fill=(233, 221, 194), anchor="mm")
    d.text((W / 2, 1520), "22 张大牌 · 56 张小牌 · 牌阵与读牌法", font=ImageFont.truetype(FONT_YH, 34), fill=(150, 140, 120), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=92)
    return buf.getvalue()


# ------------------------------------------------------------------ EPUB
XHTML = ('<?xml version="1.0" encoding="utf-8"?>\n'
         '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" '
         '"http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n'
         '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="zh-CN">\n'
         '<head><meta http-equiv="Content-Type" content="text/html; charset=utf-8"/><title>%s</title>'
         '<link rel="stylesheet" type="text/css" href="../stylesheet.css"/></head>\n'
         '<body>%s</body></html>')

KOBO_CSS = """@charset "utf-8";
html, body { margin:0; padding:0; }
body { background:#fff !important; color:#1b1b1b !important;
  font-family:"Noto Serif SC","Source Han Serif SC","Source Han Serif CN","Kobo Tsukushi Mincho","楷体","KaiTi",serif !important;
  font-size:1em !important; line-height:1.75 !important; text-align:justify; -webkit-hyphens:none; }
p { margin:0 0 0.42em 0 !important; text-indent:2em !important; font-size:1em !important; line-height:1.75 !important; }
h1,h2,h3,h4 { text-indent:0 !important; line-height:1.45 !important; margin:1.1em 0 0.55em 0 !important;
  page-break-after:avoid; font-weight:bold; }
h1 { font-size:1.42em; margin-top:1.2em; }
h1.ch { border-bottom:1px solid #d8cfb8; padding-bottom:0.35em; }
h2 { font-size:1.24em; margin-top:1.5em; }
h3 { font-size:1.08em; margin-top:1.15em; }
h3.s { border-left:4px solid #b9a77a; padding-left:0.55em; margin-top:1.25em; }
img { max-width:100% !important; height:auto !important; }
blockquote { margin:0.8em 1em !important; padding:0.25em 0.9em; border-left:3px solid #b9a77a; color:#444; }
blockquote p { text-indent:0 !important; }
blockquote.note { background:#f5f1e6; border-left:4px solid #8a6d3b; color:#2b2b2b; padding:0.4em 0.9em; }
hr { border:0; border-top:1px solid #cfc6b0; margin:1.3em 0; }
ul { margin:0.3em 0 0.6em 0 !important; padding-left:1.4em !important; }
li { text-indent:0 !important; line-height:1.7 !important; margin-bottom:0.15em; }
.kicker { text-indent:0 !important; font-size:0.82em; letter-spacing:0.12em; color:#8a6d3b; margin:0 0 0.3em 0 !important; text-align:center; }
.suben { text-indent:0 !important; text-align:center; color:#7a6f5c; font-size:0.9em; letter-spacing:0.06em; margin:-0.2em 0 1.2em 0 !important; }
.cardtitle { text-align:center; margin:0.1em 0 0.5em 0 !important; font-size:1.7em; }
.cardtitle .en { display:block; text-indent:0; font-size:0.56em; font-weight:normal; color:#7a6f5c; letter-spacing:0.08em; margin-top:0.2em; }
.cardimg { text-align:center; margin:0.3em 0 0.5em 0; }
.cardimg img { width:46%; max-width:100%; }
.kwline { text-indent:0 !important; margin:0.5em 0 0.6em 0 !important; font-size:0.95em; border-top:1px solid #d8cfb8; border-bottom:1px solid #d8cfb8; padding:0.32em 0; text-align:center; }
.kwtag { font-weight:bold; color:#8a6d3b; }
.partpage { text-align:center; }
.ptitle { text-indent:0 !important; font-size:2.0em !important; font-weight:bold; text-align:center; margin:34% 0 0.6em 0 !important; line-height:1.4; letter-spacing:0.05em; }
.psub { text-indent:0 !important; text-align:center; color:#8a7a5c; letter-spacing:0.2em; }
.qitem { text-indent:0 !important; margin:0 0 0.25em 0 !important; font-size:0.95em; line-height:1.6 !important; }
.cover { margin:0; padding:0; text-align:center; }
.cover img { max-width:100%; height:auto; }
.titlepage { margin-top:2%; text-align:center; }
.titlepage .t { font-size:1.95em; font-weight:bold; letter-spacing:0.08em; line-height:1.45; }
.titlepage .s { font-size:0.95em; color:#555; margin-top:0.5em; letter-spacing:0.08em; text-indent:0; }
.titlepage .a { font-size:1.0em; margin-top:1.1em; text-indent:0; }
.titlepage .m { font-size:0.74em; color:#666; margin-top:1.2em; line-height:1.65; text-indent:0; text-align:left; }
.toclist { list-style:none; padding-left:0; line-height:1.95; }
.toclist li { text-indent:0; }
.toclist li.l1 { font-weight:bold; margin-top:0.55em; }
.toclist li.l2 { padding-left:1.1em; font-size:0.95em; }
.toclist li.l3 { padding-left:2.2em; font-size:0.9em; color:#555; }
.toclist a { text-decoration:none; color:#1b1b1b; }
"""


def xhtml(title, body):
    return XHTML % (esc(title), body)


def build_epub(pages, nav, cover_bytes, card_files):
    uid = "urn:uuid:7b6a3d8e-3f2c-5e41-9a10-7a4c2e9d6f78"
    manifest = ['<item id="css" href="stylesheet.css" media-type="text/css"/>',
                '<item id="cover" href="text/cover.xhtml" media-type="application/xhtml+xml"/>',
                '<item id="titlepage" href="text/titlepage.xhtml" media-type="application/xhtml+xml"/>',
                '<item id="toc" href="text/toc.xhtml" media-type="application/xhtml+xml"/>',
                '<item id="coverimg" href="images/cover.jpg" media-type="image/jpeg"/>']
    spine = ['<itemref idref="cover"/>', '<itemref idref="titlepage"/>', '<itemref idref="toc"/>']
    files = {}

    files["text/cover.xhtml"] = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="zh-CN"><head><title>封面</title>'
        '<style type="text/css">@page{margin:0;padding:0}html,body{margin:0;padding:0;text-align:center}'
        'img{max-width:100%;max-height:100%}</style></head>'
        '<body class="cover"><div><img src="../images/cover.jpg" alt="封面"/></div></body></html>')

    # 书名页
    tp = ('<div class="titlepage"><p class="t">%s</p><p class="s">%s</p><p class="a">%s</p>'
          '<p class="m">一本用 22 张大牌与 56 张小牌讲清塔罗的读本。<br/>'
          '牌面图：1909 年韦特塔罗，公有领域。<br/>'
          '牌义参照 dodowo 朵朵窝手册与《其实你已经很塔罗了》《塔罗葵花宝典》《78 度的智慧》等参考书，正文为自撰讲解。<br/>'
          '仅供个人学习 · 2026 年 12 月</p></div>'
          % (esc(BOOK_TITLE), esc(BOOK_SUB), esc(BOOK_AUTHOR)))
    files["text/titlepage.xhtml"] = xhtml("书名页", tp)
    manifest.append('<item id="tp" href="text/titlepage.xhtml" media-type="application/xhtml+xml"/>')

    # 目录页
    li = []
    for lvl, label, href in nav:
        li.append('<li class="l%d"><a href="%s">%s</a></li>' % (lvl, href, esc(label)))
    toc_body = '<h1 class="ch">目　录</h1>\n<ul class="toclist">\n%s\n</ul>' % "\n".join(li)
    files["text/toc.xhtml"] = xhtml("目录", toc_body)
    manifest.append('<item id="tocx" href="text/toc.xhtml" media-type="application/xhtml+xml"/>')

    for p in pages:
        files[p["href"]] = xhtml(p["title"], p["body"])
        pid = "p" + re.sub(r"\D", "", os.path.basename(p["href"]))
        manifest.append('<item id="%s" href="%s" media-type="application/xhtml+xml"/>' % (pid, p["href"]))
        spine.append('<itemref idref="%s"/>' % pid)

    # 图片（牌面）
    for cid, path in card_files.items():
        manifest.append('<item id="i_%s" href="images/card_%s.jpg" media-type="image/jpeg"/>' % (cid, cid))

    # NCX（树形）
    root = {"id": "r", "label": "", "href": None, "children": []}
    stack = [(0, root)]
    for lvl, label, href in nav:
        node = {"label": label, "href": href, "children": []}
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        stack[-1][1]["children"].append(node)
        stack.append((lvl, node))
    counter = [0]
    play = [0]

    def emit_node(node):
        counter[0] += 1
        play[0] += 1
        kids = "".join(emit_node(ch) for ch in node["children"])
        return ('<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
                '<content src="%s"/>%s</navPoint>') % (counter[0], play[0], esc(node["label"]), node["href"], kids)

    points = "".join(emit_node(c) for c in root["children"])
    depth = max(l for l, _, _ in nav)
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="zh-CN">'
           '<head><meta name="dtb:uid" content="%s"/><meta name="dtb:depth" content="%d"/>'
           '<meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/>'
           '</head><docTitle><text>%s</text></docTitle><navMap>%s</navMap></ncx>'
           % (uid, depth, esc(BOOK_TITLE), points))

    manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="uid">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">'
           '<dc:title>%s</dc:title>'
           '<dc:creator opf:role="aut" opf:file-as="阿墨">%s</dc:creator>'
           '<dc:language>zh-CN</dc:language>'
           '<dc:identifier id="uid" opf:scheme="uuid">%s</dc:identifier>'
           '<dc:description>%s</dc:description>'
           '<dc:subject>塔罗</dc:subject><dc:subject>占卜</dc:subject><dc:subject>牌义</dc:subject>'
           '<dc:publisher>个人藏书</dc:publisher>'
           '<dc:date>%s</dc:date>'
           '<meta name="cover" content="coverimg"/>'
           '</metadata><manifest>%s</manifest><spine toc="ncx">%s</spine>'
           '<guide><reference type="cover" title="封面" href="text/cover.xhtml"/>'
           '<reference type="toc" title="目录" href="text/toc.xhtml"/>'
           '<reference type="text" title="正文" href="%s"/></guide></package>'
           % (esc(BOOK_TITLE), esc('阿墨'), uid,
              esc(BOOK_SUB + "。塔罗入门到进阶的系统读本。"), DATE,
              "".join(manifest), "".join(spine), pages[0]["href"]))

    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                 'media-type="application/oebps-package+xml"/></rootfiles></container>')

    tmp = OUT_EPUB + ".tmp"
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/toc.ncx", ncx, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/stylesheet.css", KOBO_CSS, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/images/cover.jpg", cover_bytes, zipfile.ZIP_STORED)
        for cid, path in card_files.items():
            z.writestr("OEBPS/images/card_%s.jpg" % cid, open(path, "rb").read(), zipfile.ZIP_STORED)
        for href, content in files.items():
            z.writestr("OEBPS/" + href, content, zipfile.ZIP_DEFLATED)
    os.replace(tmp, OUT_EPUB)


# ------------------------------------------------------------------ 单文件 HTML
HTML_CSS = """
:root{--bg:#f7f4ec;--paper:#fffdf8;--ink:#1f1f1f;--muted:#6f6654;--gold:#8a6d3b;--line:#ddd3bd;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Serif SC","Source Han Serif SC","Songti SC",SimSun,serif;line-height:1.85;}
#side{position:fixed;left:0;top:0;bottom:0;width:300px;overflow:auto;background:#1c2136;color:#dcd3bd;padding:22px 14px 40px 18px;font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:13px;line-height:1.6}
#side h1{font-size:20px;margin:0 0 2px;color:#f3e8cd;letter-spacing:.08em}
#side .sub{color:#a99f86;font-size:12px;margin-bottom:14px}
#side a{color:#cfc6ae;text-decoration:none;display:block;padding:2px 4px;border-radius:3px}
#side a:hover{color:#fff;background:rgba(255,255,255,.08)}
#side .l1{margin-top:9px;color:#f0e5cb;font-weight:bold}
#side .l2{padding-left:12px}
#side .l3{padding-left:26px;color:#b3aa94;font-size:12px}
#main{margin-left:300px;padding:40px 48px 120px;max-width:900px}
.chapter{background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:46px 54px 54px;margin:0 0 28px;box-shadow:0 1px 3px rgba(60,50,30,.06)}
.partpage{background:transparent;border:0;box-shadow:none;text-align:center;padding:90px 0 70px;margin:0}
.ptitle{font-size:34px;font-weight:700;letter-spacing:.1em;margin:0}
h1.ch{font-size:28px;margin:0 0 .5em;border-bottom:1px solid var(--line);padding-bottom:.35em}
h2{font-size:21px;margin:1.5em 0 .5em}
h3{font-size:17px;margin:1.2em 0 .4em}
h3.s{border-left:4px solid #b9a77a;padding-left:10px}
p{margin:0 0 .55em;text-indent:2em;text-align:justify}
blockquote{margin:.9em 1em;padding:.3em 1em;border-left:3px solid #b9a77a;color:#444}
blockquote p{text-indent:0}
blockquote.note{background:#f5f1e6;border-left-color:var(--gold)}
li{margin-bottom:.2em}
hr{border:0;border-top:1px solid var(--line);margin:1.4em 0}
.kicker{text-indent:0;text-align:center;font-size:13px;color:var(--gold);letter-spacing:.15em;margin-bottom:4px}
.suben{text-indent:0;text-align:center;color:var(--muted);font-size:14px;margin:-.3em 0 1.2em}
.cardtitle{text-align:center;margin:.1em 0 .5em;font-size:32px}
.cardtitle .en{display:block;font-size:.5em;font-weight:normal;color:var(--muted);letter-spacing:.08em;margin-top:4px}
.cardimg{text-align:center;margin:10px 0 14px}
.cardimg img{width:230px;max-width:100%;height:auto;border-radius:4px;box-shadow:0 3px 14px rgba(0,0,0,.25)}
.kwline{text-indent:0;text-align:center;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:6px 0;font-size:15px;margin:8px 0 10px}
.kwtag{font-weight:bold;color:var(--gold)}
.qitem{text-indent:0;margin:0 0 .2em;font-size:15px}
.cover-page{text-align:center;padding:40px 0 20px}
.cover-page img{width:320px;max-width:70%;border-radius:6px;box-shadow:0 10px 40px rgba(0,0,0,.4)}
@media(max-width:820px){#side{position:static;width:auto;height:auto}#main{margin-left:0;padding:18px}.chapter{padding:26px 20px}}
"""


def build_html(pages, nav, cover_bytes, card_paths):
    cover_b64 = base64.b64encode(cover_bytes).decode()
    anchors = {}
    out = ['<div id="side"><h1>%s</h1><div class="sub">%s</div>' % (esc(BOOK_TITLE), esc(BOOK_SUB))]
    for i, (lvl, label, href) in enumerate(nav):
        aid = "s%d" % i
        anchors[href] = aid
        out.append('<a class="l%d" href="#%s">%s</a>' % (lvl, aid, esc(label)))
    out.append("</div><div id=\"main\">")
    out.append('<div class="cover-page"><img src="data:image/jpeg;base64,%s" alt="封面"/></div>' % cover_b64)
    # 图片 base64 替换（逐页替换后再拼接）
    def embed(body):
        for cid, path in card_paths.items():
            tag = 'src="../images/card_%s.jpg"' % cid
            if tag in body:
                b64 = base64.b64encode(open(path, "rb").read()).decode()
                body = body.replace(tag, 'src="data:image/jpeg;base64,%s"' % b64)
        return body
    seq = []
    for p in pages:
        aid = anchors.get(p["href"], "")
        seq.append('<a id="%s"></a>\n%s' % (aid, embed(p["body"])))
    out.append("\n".join(seq))
    out.append("</div>")
    doc = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>'
           '<meta name="viewport" content="width=device-width,initial-scale=1"/>'
           '<title>%s · %s</title><style>%s</style></head><body>%s</body></html>'
           % (esc(BOOK_TITLE), esc(BOOK_SUB), HTML_CSS, "\n".join(out)))
    open(OUT_HTML, "w", encoding="utf-8").write(doc)


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    cards, suits = load_cards()
    # 封面用星星（major_17）
    star = [c for c in cards if c["id"] == "major_17"][0]
    cover_bytes = make_cover(os.path.join(DBDIR, star["image"]))
    open(os.path.join(ROOT, "cover_1264x1680.jpg"), "wb").write(cover_bytes)

    pages, nav = build_structure(cards, suits)
    card_files = {c["id"]: os.path.join(DBDIR, c["image"]) for c in cards}
    build_epub(pages, nav, cover_bytes, card_files)

    if "--no-html" not in sys.argv:
        build_html(pages, nav, cover_bytes, card_files)

    # 统计
    han = 0
    for p in pages:
        txt = re.sub(r"<[^>]+>", "", p["body"])
        han += sum(1 for ch in txt if "\u4e00" <= ch <= "\u9fff")
    print("pages %d  nav %d  cards %d  han %d  epub %.2f MB" % (
        len(pages), len(nav), len(cards), han, os.path.getsize(OUT_EPUB) / 1048576))
    if os.path.exists(OUT_HTML):
        print("html %.2f MB" % (os.path.getsize(OUT_HTML) / 1048576), " time %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
