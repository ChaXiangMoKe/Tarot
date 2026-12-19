# -*- coding: utf-8 -*-
"""把 E:/fanju 下有文字层的塔罗书籍转成参考文本 md，输出到技能 references/books/。"""
import os, re, io, zipfile, html
import pymupdf

SRC = "E:/fanju"
OUT = r"C:/Users/cwl/.workbuddy/skills/tarot-card-reference/references/books"


def body_size(doc):
    from collections import Counter
    c = Counter()
    for p in doc:
        for bl in p.get_text("dict")["blocks"]:
            if bl.get("type") != 0:
                continue
            for ln in bl["lines"]:
                for sp in ln["spans"]:
                    c[round(sp["size"], 1)] += len(sp["text"])
    return c.most_common(1)[0][0]


def pdf_blocks(path):
    """块级段落 + 字号判标题（适合排版规整的书）。"""
    d = pymupdf.open(path)
    bs = body_size(d)
    out = []
    for pi, p in enumerate(d):
        for x in p.get_text("blocks"):
            if x[6] != 0:
                continue
            lines = [l.strip() for l in x[4].split("\n") if l.strip()]
            if not lines:
                continue
            if len(lines) == 1 and re.fullmatch(r"\d{1,3}", lines[0]):
                continue
            # 取块内最大字号
            mx = bs
            for bl in p.get_text("dict")["blocks"]:
                if bl.get("type") == 0 and abs(bl["bbox"][1] - x[1]) < 1:
                    for ln in bl["lines"]:
                        for sp in ln["spans"]:
                            mx = max(mx, round(sp["size"], 1))
            t = "".join(lines)
            if mx >= bs + 3:
                out.append("\n## " + t + "\n")
            else:
                out.append(t + "\n")
    return "".join(out)


def pdf_flow(path):
    """行流式：按字号标标题、以行尾空格/空行断段（适合逐行硬换行的译本）。"""
    d = pymupdf.open(path)
    bs = body_size(d)
    out, buf = [], []
    for p in d:
        head = set()
        for bl in p.get_text("dict")["blocks"]:
            if bl.get("type") != 0:
                continue
            for ln in bl["lines"]:
                txt = "".join(sp["text"] for sp in ln["spans"]).strip()
                mx = max((round(sp["size"], 1) for sp in ln["spans"]), default=bs)
                if txt and mx >= bs + 1.5 and len(txt) < 60:
                    head.add(txt)
        raw = p.get_text()
        for line in raw.split("\n"):
            s = line.strip()
            if not s:
                if buf:
                    out.append("".join(buf) + "\n")
                    buf = []
                continue
            if s in head:
                if buf:
                    out.append("".join(buf) + "\n")
                    buf = []
                out.append("\n## " + s + "\n")
                continue
            if re.fullmatch(r"\d{1,3}", s) and not buf:
                continue
            buf.append(s)
            if line != line.rstrip():
                out.append("".join(buf) + "\n")
                buf = []
        if buf:
            out.append("".join(buf) + "\n")
            buf = []
    txt = "".join(out)
    return re.sub(r"\n{3,}", "\n\n", txt)


def pdf_slides(paths):
    """PPT 型 PDF：每页一组要点。"""
    out = []
    for path in paths:
        d = pymupdf.open(path)
        name = os.path.basename(path)
        out.append(f"\n## {name}\n")
        for pi, p in enumerate(d):
            lines = [l.strip() for l in p.get_text().split("\n") if l.strip()]
            if not lines:
                continue
            out.append(f"\n### 第 {pi + 1} 页\n" + "\n".join("- " + l for l in lines) + "\n")
    return "".join(out)


def epub_text(path):
    z = zipfile.ZipFile(path)
    parts = []
    for n in sorted(z.namelist()):
        if not (n.endswith(".html") or n.endswith(".xhtml")):
            continue
        try:
            raw = z.read(n).decode("utf-8")
        except UnicodeDecodeError:
            raw = z.read(n).decode("gb18030", "ignore")
        raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", raw)
        raw = re.sub(r"(?i)<(br|/p|/div|/h\d|/li)[^>]*>", "\n", raw)
        raw = re.sub(r"<[^>]+>", "", raw)
        raw = html.unescape(raw)
        lines = [l.strip() for l in raw.split("\n") if l.strip()]
        if lines:
            parts.append("\n## " + n + "\n" + "\n".join(lines) + "\n")
    return "".join(parts)


def clean(s):
    s = s.replace("\u00a0", " ").replace("\ufeff", "")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip() + "\n"


def save(name, head, body):
    p = os.path.join(OUT, name)
    io.open(p, "w", encoding="utf-8").write(head + "\n" + clean(body))
    print(name, os.path.getsize(p), "bytes", len(clean(body)), "chars")


# 04 Ouspensky
t = pdf_flow(os.path.join(SRC, "The Symbolism of the Tarot (Ouspensky)塔罗牌的象征意义中文译本 (Ouspensky邬斯宾斯基，张欣荣翻译).pdf"))
save("04-塔罗牌的象征意义_乌斯宾斯基.md",
     "# 《塔罗牌的象征意义》（The Symbolism of the Tarot）\n\n> 作者：P. D. Ouspensky（邬斯宾斯基），译者：张欣荣。29 页中文译本，文字层提取（保留原书小标题）。\n> 该书讲 22 张大牌的象征主义哲学，不逐张列牌义，适合解大牌时作背景参考。\n",
     t)

# 05 藏宝
t = pdf_blocks(os.path.join(SRC, "塔罗的藏宝：不讲牌面的牌意书（第二版） (沙若).pdf"))
save("05-塔罗的藏宝_沙若.md",
     "# 《塔罗的藏宝：不讲牌面的牌意书》（第二版）\n\n> 作者：沙若。187 页，文字层提取（按块分段、字号判标题）。\n> 该书「不讲牌面、不讲对应、不讲入门」，只讲韦特塔罗牌意（以花色/数字/宫廷为纲）。\n",
     t)

# 06 系统课（PPT 型）
t = pdf_slides([os.path.join(SRC, f) for f in [
    "塔罗占卜系统课之一【塔罗入门】（上）.pdf",
    "塔罗占卜系统课之二【塔罗入门】（中）.pdf",
    "塔罗占卜系统课之三【塔罗入门】（下）.pdf"]])
save("06-塔罗占卜系统课_上中下.md",
     "# 《塔罗占卜系统课：塔罗入门》（上 / 中 / 下）\n\n> 皇家圣学院 Milk 主讲，共 101 页 PPT 导出 PDF，仅提取页面文字（要点式，无讲义正文）；含大量重复水印文字。\n",
     t)

# 07 设计体系划分
t = pdf_flow(os.path.join(SRC, "关于塔罗牌设计体系划分.pdf"))
save("07-关于塔罗牌设计体系划分.md",
     "# 关于塔罗牌设计体系划分\n\n> 作者：迈都隐士（2011-11-22，来源凤凰网星座）。5 页短文，文字层提取。\n",
     t)

# 08 epub 读牌21式
t = epub_text(os.path.join(SRC, "塔罗读牌21式 (Mary K Greer).epub"))
save("08-塔罗读牌21式_节选.md",
     "# 《塔罗读牌21式》Mary K. Greer（epub 节选）\n\n> 源文件仅有 2 个正文 html（约 5 万字），疑为节选版，非全书；文字层提取。\n",
     t)

# 09 奥修禅塔罗（非韦特）
raw = open(os.path.join(SRC, "奥修禅塔罗牌[附图]（版本二）.txt"), "rb").read().decode("gb18030", "ignore")
save("09-奥修禅塔罗牌_非韦特体系.md",
     "# 奥修禅塔罗牌（Osho Zen Tarot）\n\n> ⚠️ **非韦特体系**：本库其余资料均为韦特/马赛系塔罗，奥修禅塔罗是独立体系（禅卡 79 张，含「师父」牌），牌名与释义不能与韦特 78 张互换。\n> 来源：网络 txt（GB18030），仅文字层。\n",
     raw)
