# 塔罗牌 78 张综合牌义查询库

以 **dodowo 朵朵窝《Polly的奇幻世界塔罗牌·用户手册》为主数据**，三本经典塔罗参考书（《其实你已经很塔罗了》《塔罗葵花宝典》《78度的智慧》）为辅助字段。

## 直接使用

| 文件 | 用途 |
|---|---|
| `../塔罗牌查询.html` | **可视化查询页 · 完整版**（朵朵窝主数据 + 三本参考书；文字与 78 张韦特牌面图全部内嵌，离线可用；含「阅读 / 图鉴」两种视图） |
| `../塔罗牌查询_参考资料版.html` | **可视化查询页 · 参考资料版**（**不含朵朵窝**，只有《其实你已经很塔罗了》+《塔罗葵花宝典》+《78度的智慧》；78 张韦特牌面图保留，页头可与完整版互切） |
| `tarot_db.json` | 程序/脚本查询用，嵌套结构（主数据 + 三套辅助） |
| `tarot_db.csv` | Excel / WPS 打开（UTF-8 BOM，含换行的引号字段） |
| `query_tarot.py` | 命令行查询工具 |
| `tarot_db.js` | `window.TAROT_DB`，二次开发/自定义页面用 |
| `recognize_photo.py` | **照片识牌**：输入拍的牌面照片（1 张最多 3 张牌），输出识别结果 + 78 张核对表（见下） |

### 命令行示例

```bash
python query_tarot.py 愚人                 # 打印主数据 + 三套辅助
python query_tarot.py 星币皇后             # 别名可命中「星币女皇」
python query_tarot.py 权杖2 --only polly   # 只看朵朵窝主数据（可选 ref02 / ref01 / ref03）
python query_tarot.py 愚人 --source ref     # 只看三本参考书（不含朵朵窝；搜索也只搜参考书）
python query_tarot.py --suit 宝剑 --rank 侍从
python query_tarot.py --search 承诺 --list # 全文检索（四套文本）
python query_tarot.py --arcana major --list
python query_tarot.py --json 星币ACE
```

## 数据规模

| 来源 | 角色 | 字符数 | 结构 |
|---|---|---|---|
| dodowo Polly 用户手册（2025-07-02） | **主** | 13,060 | 关键词(大牌 22)、牌面意象(大牌 22)、正位、逆位（78 张） |
| 《其实你已经很塔罗了》Paul Fenton-Smith | 辅 ref02 | 112,102 | 牌面意象、大体意义、两性关系、倒立（78 张；审判缺两性；权杖三/圣杯三缺「大体」标题） |
| 《塔罗葵花宝典》向日葵 | 辅 ref01 | 79,256 | 整段（简体文字版 101 页，78 张全；未拆正逆位；正文含牌面/正逆位/占星小标题） |
| 《78度的智慧》Rachel Pollack | 辅 ref03 | 117,883 | 整段（中文珍藏版 422 页扫描版全本 OCR，繁体转简体；按牌名切段，章名与起始页码见 chapter/page） |

## 命名规范（主数据为准）

- 大牌：愚人、魔术师、女祭司、**女皇**、皇帝、教皇、恋人、战车、力量、隐士、命运之轮、正义、**倒吊人**、死神、节制、恶魔、高塔、星星、月亮、太阳、审判、世界
- 小牌：`权杖/圣杯/宝剑/星币` + `ACE / 2…10 / 侍从 / 骑士 / 女皇 / 国王`（例：`星币ACE`、`权杖女皇`）
- `aliases` 收录通行译名与其他写法：`女教皇→女祭司`、`皇后→女皇`、`悬吊者→倒吊人`、`星币↔五角星↔钱币`、`侍从↔侍卫`、`ACE↔一↔首牌`、英文名等。
- ID：`major_00…major_21`；小牌 `{wands|cups|swords|pentacles}_{ace|02…10|page|knight|queen|king}`

## JSON 字段

```
meta        版本、来源、字段说明、版权提示
cards[78]   order, id, arcana, arcana_cn, suit, suit_cn, element, rank, number,
            name_cn, name_en, polly_title, aliases,
            image, image_source, image_wide,
            polly  { keywords, image_meaning, upright, reversed, text_chars }
            ref02  { name_original, image_meaning, upright_general, upright_relationships, reversed, text_chars, data_notes }
            ref01  { title, text, partial }
            ref03  { title, title_en, chapter, page, text }
            data_notes
```

## 牌面图

- **当前查询库牌面 = 1909 版韦特塔罗（Rider-Waite-Smith）**：`card_images_rws/<序号>_<id>.jpg`，78 张，取自 Wikimedia Commons（Pamela Colman Smith 绘，公有领域），原图统一缩到宽 400 px（JPEG q88，单张约 130 KB，共 10.6 MB）；`index.json` 记录 Commons 源文件名 `source`、尺寸 `size`、字节数。下载脚本 `fetch_rws_images.py`（走本机代理 `http://127.0.0.1:7897`，可用环境变量 `RWS_PROXY` 覆盖；已存在的同名条目会跳过）。
- 查询页内嵌时再缩到 300 px 宽（JPEG q84），详情页展示宽 222 px，图注统一为「韦特塔罗牌面 · 1909（公有领域）」，不再有手册页码与宽图双幅。
- `tarot_db.json` 里 `image` 是相对路径（`card_images_rws/xx.jpg`），`image_source` 为图源说明，`image_wide` 恒为 `false`。
- **旧图（保留备查 / 照片识牌模板）**：`card_images/<序号>_<id>.jpg` 为原 Polly 手册内文裁图（每张约 191×280 px；权杖骑士为并排双图 308×207）。`recognize_photo.py` 仍用这批 Polly 图做模板（实体牌是朵朵窝 Polly 套牌）；如要识别韦特实体牌，需把模板改为 `card_images_rws/`。

## 照片识牌（肯定不是 AI / 不联网）

`recognize_photo.py` 用 **OpenCV SIFT 特征点 + RANSAC 单应性 + 多边形去重** 识别照片里的牌，模板就是 `card_images/` 里这 78 张 Polly 牌面（权杖骑士宽图自动拆成左右两幅当 2 个模板，共用 `wands_knight` 这个 id）。

```bash
cd D:/塔罗牌/塔罗牌数据库
python recognize_photo.py 照片文件夹                         # 识别文件夹内全部照片（不递归）
python recognize_photo.py 照片文件夹 -r                      # 含子文件夹
python recognize_photo.py IMG_001.jpg IMG_002.jpg            # 指定几个文件
python recognize_photo.py 照片文件夹 --debug 标注图目录        # 额外输出画了框和牌名的图
python recognize_photo.py 照片文件夹 --no-merge               # 不合并旧结果，只保留本次
python recognize_photo.py --report-only                      # 只按已有结果重出核对表
python recognize_photo.py 照片文件夹 --min-inliers 30         # 提高门槛（更少误识，可能漏拍小牌）
```

- 环境：直接用在 `C:\Users\cwl\.workbuddy\binaries\python\envs\default\Scripts\python.exe`（有 cv2 / numpy / Pillow）。系统 `python` 若没装 opencv，会报 `No module named 'cv2'`。
- 输出：
  - `照片识别结果.json` — 每张照片一条：`cards[]` 含 `id`、`inliers`（内点数，越多越可信）、`good`、`quad`（牌四角在原图的坐标）、`center`、`box`、`angle`（相对照片的朝向角度，约 0° 正放 / ±180° 倒放，仅作参考）。
  - `照片核对表.md` — 78 张全表标注 ✅/❌ 未拍到、出现次数、哪些照片，另列同图重复牌。
  - 每识别完一张就落盘一次；多次拍照分次运行会**按片路径合并**（同一张照片重跑会覆盖旧结果）。
- 实测口径：
  - 合成场景（1/2/3 张随机摆放、±25° 倾斜、随机缩放 160–230px 宽、JPEG q75、偶尔倒放）：1 张 15/15、2 张 30/30、3 张 45/45，0 误识；耗时约 0.2s / 0.7s / 1.4s 每张。
  - 4000×3000 手机大图（内部先缩到长边 1600px 再匹配）：3 张牌 3/3，约 2.0s/张；倒放的一张能正确给出 `angle≈-179°`。
  - 前提：模板与实体牌是同一套图（朵朵窝 Polly 手册牌面）。真实拍照若出现反光斑、圆角、牌套反光、距离远，命中率可能下降；先拍三五张跑一遍看 `inliers` 和核对表，再决定是否调 `--min-inliers`。
- 不做的：不判断正逆位作为结论（`angle` 只给朝向参考）；不处理 HEIC；同图出现同一张牌只报一次（按牌名去重，保留内点最高者）。

## 制作与校订说明（务必知悉）

1. **Polly 手册是图片版（41 页 PDF）**，主数据由 RapidOCR 逐页识别后按版式与标记（正位／逆位／关键词）切分为 78 张牌；已核对 78×正位、78×逆位、22×关键词、78 个牌名。
2. 原图 **P35「星币侍从」逆位首行**（粉色字「逆位：代表无法保有自己原来的东西，」）被 OCR 整行漏识，已放大原图核实后人工补入；该卡备注已记录。
3. OCR 仍可能残留个别形近字错误（如「怀揣→怀瑞」「模型→模形」类），**主数据为 OCR 整理稿，精确引用请对照 `../Polly塔罗牌用户手册.pdf`**。
4. 手工清理了版面水印残字（`o3opop`、`dodowo`、`d0080` 等）。
5. 原始手册本身结构性缺口：P02–P04 缺页；小牌只有正/逆位（无意象与关键词）；大牌有额外的意象与关键词。
6. ref02 原文自带的缺口与清理（20 审判缺两性；权杖三/圣杯三无「大体」小标题，内容并入 upright_general；圣杯十逆位开头误粘「权杖十」已删）逐条写在 `data_notes`。
7. ref01 已换为 101 页简体文字版（`parse_ref01_full.py` 解析，78 张全、无「（部分）」节选；`ref01_sections.json` 记 78 段，旧 OCR 版备份为 `ref01_sections_ocr_旧版.json`），整段全文 `01-塔罗葵花宝典_完整版.md`。
8. ref03 为《78度的智慧》（Rachel Pollack）中文珍藏版 422 页扫描版全本 OCR（`ocr_78.py` 用 PP-OCRv5 模型 → `78ocr_raw.json`；`parse_78.py` 按牌名切段 → `78_sections.json`，中文仍为繁体，`build_database.py` 输出时统一转简）。扫描识别可能有形近字/个别缺字，精确引用请对照原书。
9. **全库文本统一为简体中文**：`build_database.py` 输出时用 OpenCC `t2s` 转简体（助词「著」另转「着」，保留著作/著名/显著/著述等 zhù 读音词），ref02/polly 里偶见的「後」「藉」「於」等也一并转简；只做字形转换，不改台湾用语与专名。

## 重建流程（脚本）

| 脚本 | 作用 |
|---|---|
| `ocr_polly.py` | RapidOCR 识别手册 33 个内文页 → `polly_ocr_raw.json`（需装有 rapidocr_onnxruntime 的环境） |
| `parse_polly.py` | 切分 78 张主数据 → `polly_cards.json`（含 P35 补行） |
| `parse_ref01_full.py` | 解析《塔罗葵花宝典》简体文字版 101 页 → `ref01_sections.json`（78 段）+ `01-塔罗葵花宝典_完整版.md`（旧 `parse_ref01.py` 为繁体 OCR 版，已弃用） |
| `ocr_78.py` / `parse_78.py` | 《78度的智慧》422 页 PP-OCRv5 OCR → `78ocr_raw.json`；按牌名切段 → `78_sections.json`（繁体，供 build_database 转简） |
| `build_tarot_db.py` | 解析《其实你已经很塔罗了》 → `tarot_78.json/.csv`（即 ref02） |
| `fetch_rws_images.py` | 从 Wikimedia Commons 下载 78 张 1909 版韦特牌面 → `card_images_rws/` + `index.json`（需 Pillow，走本机 Clash 代理 7897） |
| `build_database.py` | 合并四源（polly + ref01 + ref02 + ref03）→ `tarot_db.json/.csv/.js`（全库 OpenCC t2s 转简体；image 指向 `card_images_rws/`，含 `image_source`） |
| `build_html.py` | 内嵌数据 + 韦特牌面图 base64（300 px / q84，列表小图 56×84），生成 `../塔罗牌查询.html` 与 `../塔罗牌查询_参考资料版.html`（需 Pillow） |
| `extract_cards.py`（旧） | 从 Polly 手册页图按色度掩码裁出 78 张牌面 → `card_images/`（现仅作照片识牌模板 / 备查，查询页不再引用） |

### 两个查询页的区别

| | `塔罗牌查询.html` | `塔罗牌查询_参考资料版.html` |
|---|---|---|
| 牌义来源 | 朵朵窝 Polly 主数据 + ref02 + ref01 + ref03 | 仅 ref02《其实你已经很塔罗了》+ ref01《塔罗葵花宝典》+ ref03《78度的智慧》 |
| 内嵌数据 | 每张牌含 `polly` 对象 | 每张牌 `polly: null`、`polly_title` 置空；`data_notes` 里涉及 Polly/朵朵窝/手册的备注句已剔除 |
| 详情页 | 主数据区块 + 三本参考书折叠 | 《其实你已经很塔罗了》直接展开为主区块 + 《塔罗葵花宝典》《78度的智慧》折叠 |
| 搜索范围 | 四套文本 + 牌名/别名 | 只有三套参考书文本 + 牌名/别名（朵朵窝独有词如「摸鱼」「内耗」搜不到） |
| 页头 | 有「→ 切到参考资料版（不含朵朵窝）」链接 | 有「→ 切到完整版（含朵朵窝）」链接 |
| 牌面图 | 78 张 1909 版韦特塔罗（公有领域），图注「韦特塔罗牌面 · 1909（公有领域）」 | 同一批 78 张韦特牌面（图注相同） |
| `query_tarot.py` | 命令行查询 |
| `recognize_photo.py` | 照片识牌：SIFT 匹配 78 张模板 → `照片识别结果.json` + `照片核对表.md` |
| `_feas/test_recognize.py` | 识牌回归测试（合成 1/2/3 张场景，随机倾斜/缩放/噪声） |

> 版权：四套文本版权分别归 dodowo 朵朵窝、Paul Fenton-Smith、向日葵、Rachel Pollack 所有，本库仅供个人学习查询，请勿公开再分发全文。

## 已打包为用户级技能

- 位置：`C:\Users\cwl\.workbuddy\skills\tarot-card-reference\`（约 30 MB），仅保留这一个塔罗技能；旧 `tarot-spread-reading` 已并入为 `references/牌阵解读方法.md`，原目录备份在 `D:/塔罗牌/_backup/skills/tarot-spread-reading/`。
- 内容：`scripts/query_tarot.py`（+`--image`，自动识别技能 `../assets/tarot_db.json`）、`scripts/recognize_photo.py`（+`--templates polly|rws`，输出到当前工作目录；韦特 400px 模板不再放大 2 倍，修复 SIFT 尺度漏牌）、`assets/tarot_db.json/.csv`（四源：polly + ref01/02/03）、`assets/card_images_rws/`、`assets/card_images_polly/`、`assets/web/` 两版 HTML、`references/books/`（01 葵花宝典完整版、02 其实你已经很塔罗了、03 78度的智慧、04–09 六本附书、`书目索引.md`）、`references/数据库说明.md`、`references/牌阵解读方法.md`。
- 2026-12-20 更新：ref01 换为 101 页简体完整版（`parse_ref01_full.py`）；新增 ref03《78度的智慧》（`ocr_78.py` + `parse_78.py`）；新增 `ocr_book.py`（通用扫描版 OCR，用于塔罗奥义/塔罗时刻）、`convert_books.py`（附书转 md）。
- 数据仍是本目录的副本；本目录重建（build_database/build_html）后需手动覆盖技能 `assets/` 与 `scripts/`。
