# 塔罗牌 78 张牌义查询库（完整工程）

个人离线塔罗资料库：以朵朵窝《Polly 的奇幻世界塔罗牌 · 用户手册》为主数据，三本经典塔罗书（《其实你已经很塔罗了》《塔罗葵花宝典》《78 度的智慧》）为结构化辅助，另有 11 本参考书全文 / OCR 转写。

> 本仓库为**私有**，仅供个人学习与查询；各书版权归原作者 / 出版方 / dodowo 朵朵窝所有，请勿公开再分发全文。

## 目录结构

| 路径 | 内容 |
|---|---|
| `塔罗牌查询.html` | 离线图鉴 · 完整版（朵朵窝 + 三本参考书，78 张韦特牌面内嵌，双击即用，不联网） |
| `塔罗牌查询_参考资料版.html` | 离线图鉴 · 参考资料版（不含朵朵窝，仅三本参考书） |
| `塔罗牌数据库/` | 数据与脚本（`README.md` 为字段说明与重建流程；`tarot_db.json/.csv/.js` 为查询库） |
| `skill/tarot-card-reference/` | 同一套资料打包的「技能」：SKILL.md + 查询/识牌脚本 + assets + references（含 11 本书 md） |
| `原始资料/` | 原始书籍 PDF / TXT / EPUB 复制存档（01 书籍、02 Polly 手册、03 其他译书） |
| `*_分析报告.md` | 早期数据来源分析报告 |

## 另一台电脑怎么用

1. `git clone` 本仓库（私有，需用你自己的 GitHub 账号登录 / PAT）。
2. **只想查牌**：直接双击 `塔罗牌查询.html`（Chrome/Edge 均可，完全离线）。
3. **要用命令行查询**：
   ```bash
   python 塔罗牌数据库/query_tarot.py 愚人
   python 塔罗牌数据库/query_tarot.py 愚人 --only ref03   # 只看《78度的智慧》（polly / ref02 / ref01 / ref03）
   python 塔罗牌数据库/query_tarot.py --search 承诺 --list
   ```
   纯标准库，无需装包；查询库文件已在 `塔罗牌数据库/` 同级。
4. **要把技能装进 WorkBuddy**：把 `skill/tarot-card-reference/` 整个复制到另一台机器的 `~/.workbuddy/skills/tarot-card-reference/`（Windows：`C:\Users\<用户名>\.workbuddy\skills\`）。
   拍照识牌 `scripts/recognize_photo.py` 另需 `opencv-python / numpy / Pillow`；OCR 脚本另需 `pymupdf / rapidocr_onnxruntime` 并自行下载 PP-OCRv5 模型到 `塔罗牌数据库/models/`（未入库，约 27 MB）。

## 数据口径（摘要）

| 来源 | 字段 | 规模 |
|---|---|---|
| dodowo 朵朵窝《Polly 用户手册》（主） | `polly.keywords / image_meaning / upright / reversed` | 约 1.3 万字 |
| 《其实你已经很塔罗了》Paul Fenton-Smith | `ref02.image_meaning / upright_general / upright_relationships / reversed` | 约 11.2 万字，78 张全 |
| 《塔罗葵花宝典》向日葵（简体文字版 101 页） | `ref01.title / text / partial` | 约 7.9 万字，78 张全 |
| 《78 度的智慧》Rachel Pollack（422 页扫描版 OCR） | `ref03.title / title_en / chapter / page / text` | 约 11.8 万字，78 张 |

- 全库文本统一为简体中文（OpenCC t2s 字形转换 + 助词「著→着」「藉→借」，不改台湾用语）。
- 牌面图为 1909 版韦特塔罗（Rider-Waite-Smith，公有领域，Wikimedia Commons）。
- 扫描版 OCR（ref03、塔罗奥义、塔罗时刻）存在形近字/标点误差，**精确引用请对照 `原始资料/` 原件**；详见 `塔罗牌数据库/README.md`。

## 不上传的内容（`.gitignore`）

- `.workbuddy/`（会话记录与记忆）、`_tmp_pdf78/`、`_download/`、`_backup/`、`__pycache__/`；
- 可重建的大件：`塔罗牌数据库/models/`（OCR 模型）、`塔罗牌数据库/_backup_polly图版_2026-12-18/`、`Polly塔罗牌用户手册_图片版/`。
