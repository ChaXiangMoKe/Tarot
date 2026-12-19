---
name: tarot-card-reference
description: 塔罗牌 78 张牌义查询、牌面图与牌阵解读的一站式资料技能。适用于：查单张/多张牌义（正位、逆位、牌面意象、关键词）、按花色/阶位/关键词检索、看 1909 韦特牌面图、拍照识别塔罗牌（SIFT 非 AI）、翻离线图鉴、查《其实你已经很塔罗了》《塔罗葵花宝典》《78度的智慧》原文，以及用户报出牌阵要求解牌或代抽。数据以 dodowo 朵朵窝 Polly 手册为主，三本参考书为辅。触发词：塔罗牌义、这张牌什么意思、正位、逆位、韦特、牌面图、图鉴、拍照识牌、识别塔罗牌、解牌、牌阵、抽牌、塔罗参考书。
agent_created: true
---

# 塔罗牌义查询与参考库

把「某张牌什么意思 / 某组牌怎么看 / 照片里是什么牌 / 要牌面图」变成有出处、可追溯的答案。数据全部本地离线，图片内嵌在离线图鉴里，不联网、不调外部 API。

## 何时用

| 用户诉求 | 走哪条 |
|---|---|
| 「愚人正位什么意思」「星币皇后逆位」 | A. 查牌义 |
| 「哪张牌代表承诺 / 摸鱼」「列出所有宝剑」 | A. 检索 |
| 「给我看这张牌长什么样」「要韦特牌面图」 | B. 看牌 / 图鉴 |
| 「我拍了牌，帮我认一下」「照片里有哪些牌」 | C. 拍照识牌 |
| 「帮我解这个牌阵」「抽三张牌看看」 | D. 牌阵解读 / 抽牌 |
| 「原书怎么写的」「看《塔罗葵花宝典》愚人段」「《78度的智慧》怎么说」 | E. 参考书原文（03 = 78度的智慧） |

## 数据与目录

技能根目录：`C:\Users\cwl\.workbuddy\skills\tarot-card-reference`

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant A as Agent
    participant Q as scripts/query_tarot.py
    participant D as assets/tarot_db.json
    participant I as assets/card_images_rws

    U->>A: 牌名 / 牌阵 / 照片 / 要图
    alt 查牌义
        A->>Q: 牌名 [--only] [--source] [--image]
        Q->>D: 匹配 name_cn / aliases / name_en / id
        D-->>Q: polly + ref02 + ref01 + ref03 + image
        Q-->>A: 分层文本 + 图路径
    else 拍照识牌
        A->>A: recognize_photo.py（SIFT，非 AI/不联网）
        A-->>A: 照片识别结果.json + 照片核对表.md
    else 要图鉴 / 解牌
        A->>I: 取对应牌面图 / 打开 assets/web 图鉴
        A->>A: 解牌时按 references/牌阵解读方法.md 执行
    end
    A-->>U: 结构化答复（必要时 present_files 展示牌面图）
```

资源清单：

| 路径 | 内容 |
|---|---|
| `scripts/query_tarot.py` | 牌义查询 CLI（纯标准库）：`牌名`、`--suit`、`--rank`、`--arcana`、`--search`、`--only polly\|ref02\|ref01\|ref03`、`--source ref`、`--list`、`--json`、`--image` |
| `scripts/recognize_photo.py` | 拍照识牌（OpenCV SIFT；需 cv2/numpy/Pillow） |
| `assets/tarot_db.json` | 78 张结构化牌义（主数据 polly + 辅助 ref02/ref01/ref03）；`assets/tarot_db.csv` 为表格版 |
| `assets/card_images_rws/` | 1909 版韦特塔罗牌面 78 张（400px 宽，JPEG，公有领域） |
| `assets/card_images_polly/` | 朵朵窝 Polly 手册牌面 78 张（拍照识牌默认模板） |
| `assets/web/塔罗牌查询.html` | 离线图鉴 · 完整版（朵朵窝 + 三本参考书，含图鉴视图） |
| `assets/web/塔罗牌查询_参考资料版.html` | 离线图鉴 · 参考资料版（不含朵朵窝，只有三本参考书） |
| `references/数据库说明.md` | 字段说明、数据规模、来源与重建流程（原工程 README） |
| `references/牌阵解读方法.md` | 牌阵起卦 + 正式解读方法论（全局结构、四层合参、行动清单、跨组对照） |
| `references/books/01-塔罗葵花宝典.md` | 《塔罗葵花宝典》全本（简体文字版，101 页） |
| `references/books/03-78度的智慧.md` | 《78度的智慧》全本（扫描版 OCR 转简体） |
| `references/books/02-其实你已经很塔罗了.md` | 《其实你已经很塔罗了》全本（简体） |
| `references/books/04-塔罗牌的象征意义_乌斯宾斯基.md` | 《塔罗牌的象征意义》Ouspensky 中译本（29 页，大牌象征哲学） |
| `references/books/05-塔罗的藏宝_沙若.md` | 《塔罗的藏宝：不讲牌面的牌意书》（第二版，沙若，187 页） |
| `references/books/06-塔罗占卜系统课_上中下.md` | 皇家圣学院《塔罗占卜系统课》PPT 文字要点（101 页） |
| `references/books/07-关于塔罗牌设计体系划分.md` | 迈都隐士短文（5 页） |
| `references/books/08-塔罗读牌21式_节选.md` | Mary K. Greer《塔罗读牌21式》epub 节选（约 5 万字） |
| `references/books/09-奥修禅塔罗牌_非韦特体系.md` | ⚠️ 奥修禅卡（79 张，非韦特体系，不能与韦特牌互换） |
| `references/books/10-塔罗奥义_云峰_OCR.md` | 《塔罗奥义》云峰（262 页扫描版 OCR，错字多） |
| `references/books/11-塔罗时刻_牌意部分_OCR.md` | 《塔罗时刻》牌意部分（57 页扫描版 OCR，繁体转简，双栏重排） |
| `references/books/书目索引.md` | 技能内全部书籍/资料一览（含未收录项与原因） |
| `references/两本参考书_分析报告.md`、`references/Polly手册_分析报告.md` | 来源分析报告 |

**Python 解释器**：查询脚本只需标准库，`python` 即可；拍照识牌需要 cv2，本机用
`C:/Users/cwl/.workbuddy/binaries/python/envs/default/Scripts/python.exe`（含 cv2 5.0.0 / numpy / Pillow 12.3.0）。

## 数据来源与口径

| 来源 | 角色 | 字段 | 说明 |
|---|---|---|---|
| dodowo 朵朵窝《Polly 的奇幻世界塔罗牌 · 用户手册》 | **主数据** | `polly.keywords`（仅大牌 22 张）、`polly.image_meaning`（仅大牌）、`polly.upright`、`polly.reversed` | 约 1.3 万字；原为图片长文 OCR 整理，可能残留个别形近字 |
| 《其实你已经很塔罗了》Paul Fenton-Smith | 辅助 ref02 | `ref02.image_meaning`、`upright_general`、`upright_relationships`、`reversed` | 约 11.2 万字，78 张全；20 审判缺两性小节，权杖三/圣杯三缺「大体上的意义」标题 |
| 《塔罗葵花宝典》向日葵 | 辅助 ref01 | `ref01.text`（整段）、`ref01.partial` | 约 7.9 万字，简体文字版（101 页），78 张全无节选 |
| 《78度的智慧》Rachel Pollack | 辅助 ref03 | `ref03.title/title_en/chapter/page/text` | 约 11.8 万字，扫描版全本 OCR 后按牌名切段、统一转简体；章名与起始页码见 `chapter`/`page`；可能有 OCR 形近字 |

- 全库文本为简体中文（OpenCC t2s 字形转换 + 助词「著→着 / 藉→借」，未改台湾用语）。
- 牌面图 = 1909 版韦特塔罗（Rider-Waite-Smith，Pamela Colman Smith 绘，公有领域，Wikimedia Commons）。
- 数据缺口与清理记录逐条在 `cards[].data_notes`，答复时若涉及须照实说明。

## A. 查牌义

```bash
PY="C:/Users/cwl/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
SK="C:/Users/cwl/.workbuddy/skills/tarot-card-reference"

"$PY" "$SK/scripts/query_tarot.py" 愚人                      # 主数据 + 三本参考书
"$PY" "$SK/scripts/query_tarot.py" 愚人 --only polly          # 只看朵朵窝主数据
"$PY" "$SK/scripts/query_tarot.py" 愚人 --only ref02          # 只看《其实你已经很塔罗了》
"$PY" "$SK/scripts/query_tarot.py" 愚人 --only ref01          # 只看《塔罗葵花宝典》整段
"$PY" "$SK/scripts/query_tarot.py" 愚人 --only ref03          # 只看《78度的智慧》对应段
"$PY" "$SK/scripts/query_tarot.py" 愚人 --source ref          # 不含朵朵窝（参考资料口径）
"$PY" "$SK/scripts/query_tarot.py" 星币皇后                  # 别名 → 星币女皇
"$PY" "$SK/scripts/query_tarot.py" --suit 宝剑 --rank 侍从    # 按花色+阶位筛选
"$PY" "$SK/scripts/query_tarot.py" --arcana major --list     # 列出 22 张大牌
"$PY" "$SK/scripts/query_tarot.py" --search 承诺              # 四套文本全文关键词
"$PY" "$SK/scripts/query_tarot.py" 愚人 --json                # 结构化 JSON
"$PY" "$SK/scripts/query_tarot.py" 愚人 --image               # 附牌面图绝对路径
```

- 牌名可写中文主名、常见别名（星币皇后 / 五角星 / 权杖女皇 / 吊人…）、英文名、id（`major_00`、`wands_knight`）。
- 默认输出按「主数据（朵朵窝）→ 辅助《其实你已经很塔罗了》→ 辅助《塔罗葵花宝典》→ 辅助《78度的智慧》」分层。
- **答复组织**：先给主数据（关键词 / 牌面意象 / 正位 / 逆位），再按需补参考书要点；引用 `ref01` 时若 `partial=true`，写明「原书标注：部分」。不要编造库外牌义。
- 多张牌对比时，用一张表按牌列「正位 / 逆位 / 关键词」，再展开差异，不要把 78 张全量倒出来。

## B. 看牌面 / 图鉴

- 单张牌图：`query_tarot.py 牌名 --image` 给出绝对路径（`assets/card_images_rws/<序号>_<id>.jpg`），用 `present_files` 展示给用户。
- 多张要看图鉴：`present_files` 打开 `assets/web/塔罗牌查询.html`（或 `塔罗牌查询_参考资料版.html`），页内可切「阅读 / 图鉴」并互链。
- 图片是 1909 韦特牌面；牌义文字来自朵朵窝手册与三本参考书，配图与原手册插画细节可能不同（页脚已有说明）。

## C. 拍照识牌（非 AI、不联网）

```bash
PY="C:/Users/cwl/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
SK="C:/Users/cwl/.workbuddy/skills/tarot-card-reference"
cd <用户照片所在目录或工作目录>
"$PY" "$SK/scripts/recognize_photo.py" 照片文件夹 --debug 标注图目录
"$PY" "$SK/scripts/recognize_photo.py" IMG_001.jpg IMG_002.jpg
"$PY" "$SK/scripts/recognize_photo.py" 照片文件夹 -r
"$PY" "$SK/scripts/recognize_photo.py" 照片文件夹 --templates rws   # 用韦特牌模板
"$PY" "$SK/scripts/recognize_photo.py" --report-only                # 只按已有结果重出核对表
```

- 算法：SIFT 特征 + RANSAC 单应性 + 重叠去重（OpenCV，纯本地，不用 AI / 不联网）。
- 模板：`--templates polly`（**默认**，朵朵窝 Polly 牌面 = 用户实体牌）；`--templates rws`（1909 韦特牌面）。
- 局限：一套模板只认同一套牌面；照片 1 张建议 ≤3 张牌、避免强反光/遮挡；同张照片同名只报一次。
- 输出写到**当前工作目录**：`照片识别结果.json`（每张照片的 `cards[]`：`id`、`inliers`、`quad`、`center`、`box`、`angle`）与 `照片核对表.md`（78 张 ✅/❌）。`--debug` 目录输出画框标注图。
- `angle` 仅作朝向参考（≈0° 正放 / ≈±180° 倒放），不替用户判正逆位结论。
- 实测（合成场景）：Polly 模板 3 张 3/3；RWS 模板 3 张 3/3（含倒放与 12° 倾斜）。

## D. 牌阵解读 / 抽牌

用户报出「正位/逆位 + 牌名」或要求「解牌 / 抽牌 / 起卦」时，先读 `references/牌阵解读方法.md` 并按其执行：先全局结构（重复牌、元素分布与缺席元素、大牌占比、正逆分布）→ 声明格位设定 → 逐格引底本 → 四层合参 → 行动清单；代抽用 `secrets` 记录起卦时间与熵源。牌义一律用 `query_tarot.py` 取本库数据，不凭记忆改写。

## E. 参考书原文

- 结构化字段优先：`query_tarot.py 牌名 --only ref02` / `--only ref01` / `--only ref03`。
- 需要原文上下文时用 Grep 在 `references/books/*.md` 里按牌名定位，再局部 `Read`（`offset`/`limit`）。
- **不要整本读取** `references/books/*.md`（01/02/03 三本牌义主书合计约 32 万字，04–09 附书约 28 万字）；按需 Grep + 局部 Read。
- `assets/tarot_db.json` 里的 `ref01.text` / `ref03.text` 均为简体转写；`references/books/01-塔罗葵花宝典.md`、`03-78度的智慧.md` 同为简体转写。

## 硬约束

- 牌义以库为准；库内没有的就说没有，不补写想象。引用原文不改字，汇总时标明来源。
- 逆位不等于坏消息（如宝剑 8 逆位是解脱、权杖 10 逆位是卸下）；不写命运判决，收尾给边界说明。
- 数据缺口照实说：`polly` 小牌无关键词/牌面意象；`ref02` 个别小节缺失；`ref03` 为扫描版 OCR，个别形近字/缺字可能残留；OCR 可能有形近字。
- 版权：四套牌义文字版权归 dodowo 朵朵窝、Paul Fenton-Smith、向日葵、Rachel Pollack 所有，仅供个人学习查询，勿公开再分发全文；韦特牌面图为公有领域。

## 维护

数据源工程在 `D:\塔罗牌\塔罗牌数据库`（`build_database.py` / `build_html.py` / `README.md`），重建后用本文件清单里的同名文件覆盖技能 `assets/` 与 `scripts/` 即可。来源与字段详见 `references/数据库说明.md`。
