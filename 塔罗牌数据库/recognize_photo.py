# -*- coding: utf-8 -*-
"""识别 Polly 塔罗牌照片里有哪些牌（朵朵窝 78 张牌面）

不用 AI / 不用联网：OpenCV SIFT 特征点 + RANSAC 单应性定位 + 去重。
模板是 card_images/ 里的 78 张牌面图（权杖骑士宽图已拆成左右两幅分别作模板）。

用法（在 塔罗牌数据库 目录下）：
  python recognize_photo.py 照片文件夹
  python recognize_photo.py IMG_001.jpg IMG_002.jpg
  python recognize_photo.py 照片文件夹 -r                 # 递归子文件夹
  python recognize_photo.py 照片文件夹 --debug 标注图目录   # 输出画了框的图
  python recognize_photo.py 照片文件夹 --no-merge          # 只保留本次结果
  python recognize_photo.py --report-only                   # 只按已有结果重新出核对表

结果默认合并写入 照片识别结果.json，并按 78 张全表输出核对表。
"""
import os, sys, json, glob, time, argparse, datetime
import numpy as np
import cv2
from PIL import Image, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
# 数据库：项目内（脚本同级）或技能内（../assets）
DB_PATH = None
for _cand in (os.path.join(BASE, "tarot_db.json"), os.path.join(BASE, "..", "assets", "tarot_db.json")):
    if os.path.isfile(_cand):
        DB_PATH = os.path.abspath(_cand)
        break
if not DB_PATH:
    sys.exit("找不到 tarot_db.json（应在脚本同级或 ../assets/ 下）")
ASSET_DIR = os.path.dirname(DB_PATH)

# 模板目录：polly=朵朵窝 Polly 牌面（实体牌默认）；rws=1909 韦特牌面
TEMPLATE_DIRS = {
    "polly": [os.path.join(ASSET_DIR, "card_images_polly"), os.path.join(ASSET_DIR, "card_images"), os.path.join(BASE, "card_images")],
    "rws": [os.path.join(ASSET_DIR, "card_images_rws"), os.path.join(BASE, "card_images_rws")],
}


def resolve_templates_dir(kind):
    for d in TEMPLATE_DIRS[kind]:
        if os.path.isdir(d):
            return d
    sys.exit(f"找不到模板目录（{kind}）：{TEMPLATE_DIRS[kind]}")


# 结果默认写到当前工作目录，避免往技能目录里写文件
RESULT_PATH = os.path.join(os.getcwd(), "照片识别结果.json")
REPORT_PATH = os.path.join(os.getcwd(), "照片核对表.md")

IMG_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff")


def imread_bgr(path):
    """PIL 读取（处理中文路径与 EXIF 旋转），返回 BGR uint8。"""
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    rgb = np.asarray(im.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def card_meta():
    db = json.load(open(DB_PATH, encoding="utf-8"))
    return {c["id"]: c for c in db["cards"]}, [c["id"] for c in db["cards"]]


# ---------------- 模板 ----------------
def split_wide(img, n_parts=2):
    """把并排两幅的宽图沿中间空白缝隙拆开（权杖骑士）。"""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    col_content = (gray < 242).sum(0)
    lo, hi = int(w * 0.35), int(w * 0.65)
    # 在中间区域找「空白列」最长的一段作为缝隙
    low = col_content < max(4, int(h * 0.02))
    runs = []
    st = None
    for x in range(lo, hi):
        if low[x] and st is None:
            st = x
        elif not low[x] and st is not None:
            runs.append((st, x)); st = None
    if st is not None:
        runs.append((st, hi))
    if runs:
        a, b = max(runs, key=lambda r: r[1] - r[0])
        cut = (a + b) // 2
    else:
        cut = w // 2
    halves = [img[:, :cut], img[:, cut:]]
    out = []
    for p in halves:
        g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY)
        cc = (g < 242).sum(0)
        xs = np.where(cc > 2)[0]
        if len(xs) > 20:
            x0 = max(0, int(xs[0]) - 2)
            x1 = min(p.shape[1], int(xs[-1]) + 3)
            p = p[:, x0:x1]
        out.append(p)
    return [p for p in out if p.shape[1] > 30], cut


def build_templates(cards_dir):
    sift = cv2.SIFT_create(nfeatures=600, contrastThreshold=0.03)
    templates = []
    files = sorted(f for f in glob.glob(os.path.join(cards_dir, "*.jpg")))
    for f in files:
        cid = os.path.basename(f).split("_", 1)[1][:-4]
        img = imread_bgr(f)
        if img is None:
            print("WARN 模板读取失败:", f)
            continue
        h, w = img.shape[:2]
        parts = [img]
        if w / h > 1.1:
            parts, cut = split_wide(img)
            print(f"  宽图拆分为 {len(parts)} 幅: {cid} (cut={cut})")
        for pi, p in enumerate(parts):
            # 小模板（Polly 约 190px 宽）放大 2 倍补特征；韦特模板本身 400px 宽，保持原尺寸，
            # 否则与照片里 ~220px 的牌差 3.5 倍以上，SIFT 尺度匹配会漏牌。
            if p.shape[1] < 300:
                p2 = cv2.resize(p, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            else:
                p2 = p
            gray = cv2.cvtColor(p2, cv2.COLOR_BGR2GRAY)
            kp, des = sift.detectAndCompute(gray, None)
            if des is None or len(kp) < 10:
                print("WARN 模板特征过少:", cid, pi, 0 if kp is None else len(kp))
                continue
            templates.append({
                "id": cid,
                "part": pi,
                "pts": np.float32([k.pt for k in kp]),
                "des": des,
                "wh": (p2.shape[1], p2.shape[0]),
            })
    return templates, sift


# ---------------- 识别 ----------------
def _poly_overlap_ratio(a, b):
    inter, _ = cv2.intersectConvexConvex(a.astype(np.float32), b.astype(np.float32))
    if inter <= 0:
        return 0.0
    area_a = cv2.contourArea(a.astype(np.float32))
    area_b = cv2.contourArea(b.astype(np.float32))
    m = min(area_a, area_b)
    return inter / m if m > 0 else 0.0


def find_cards(bgr, templates, sift_q, min_inliers=20, max_dim=1600, ratio=0.78):
    """返回识别到的牌列表（已去重）：id、内点数、quad（原图坐标）、中心、角度。"""
    h0, w0 = bgr.shape[:2]
    scale = min(1.0, max_dim / float(max(h0, w0)))
    if scale < 1.0:
        qimg = cv2.resize(bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    else:
        qimg = bgr
    gray = cv2.cvtColor(qimg, cv2.COLOR_BGR2GRAY)
    qp, qd = sift_q.detectAndCompute(gray, None)
    if qd is None or len(qp) < 15:
        return []
    qp = np.float32([k.pt for k in qp])
    bf = cv2.BFMatcher(cv2.NORM_L2)

    cands = []
    for t in templates:
        knn = bf.knnMatch(qd, t["des"], k=2)
        good = [m for m, n in knn if m.distance < ratio * n.distance]
        if len(good) < 10:
            continue
        src = qp[[m.queryIdx for m in good]]
        dst = t["pts"][[m.trainIdx for m in good]]
        H, inl = cv2.findHomography(dst, src, cv2.RANSAC, 5.0)  # 模板坐标 -> 查询图坐标
        if H is None or inl is None:
            continue
        n = int(inl.sum())
        if n < min_inliers:
            continue
        w, h = t["wh"]
        quad = cv2.perspectiveTransform(
            np.float32([[[0, 0]], [[w, 0]], [[w, h]], [[0, h]]]), H).reshape(-1, 2)
        e1 = quad[1] - quad[0]
        e2 = quad[3] - quad[0]
        l1 = float(np.linalg.norm(e1))
        l2 = float(np.linalg.norm(e2))
        if l1 < 40 or l2 < 40:
            continue
        r = (l1 / l2) / (w / h)
        if not (0.55 < r < 1.8):
            continue
        cosang = abs(float(e1 @ e2) / (l1 * l2))
        if cosang > 0.35:
            continue
        if not cv2.isContourConvex(quad.astype(np.float32).reshape(-1, 1, 2)):
            continue
        cands.append({"id": t["id"], "inliers": n, "good": len(good), "quad": quad / scale})

    cands.sort(key=lambda c: -c["inliers"])
    chosen = []
    for c in cands:
        dup = False
        for o in chosen:
            if _poly_overlap_ratio(c["quad"], o["quad"]) > 0.35:
                dup = True
                break
            ca, cb = c["quad"].mean(0), o["quad"].mean(0)
            ra = np.linalg.norm(c["quad"] - ca, axis=1).max()
            rb = np.linalg.norm(o["quad"] - cb, axis=1).max()
            if np.linalg.norm(ca - cb) < 0.45 * (ra + rb):
                dup = True
                break
        if not dup:
            chosen.append(c)

    # 同一张牌名只报一次（一副牌里没有重复牌；权杖骑士左右两幅拆成两个模板时也只留一个）
    seen_ids = {}
    for c in chosen:
        if c["id"] not in seen_ids:
            seen_ids[c["id"]] = c
    chosen = list(seen_ids.values())

    out = []
    for c in chosen:
        quad = c["quad"]
        cx, cy = quad.mean(0)
        # 牌面朝向：模板上边中点相对中心的方向；0=正放，180=倒放
        top = quad[0:2].mean(0)
        v = top - np.array([cx, cy])
        ang = (np.degrees(np.arctan2(v[0], -v[1])) + 360.0) % 360.0
        # 归一化到 (-180,180]，正放≈0，倒放≈±180
        if ang > 180:
            ang -= 360
        xs, ys = quad[:, 0], quad[:, 1]
        out.append({
            "id": c["id"],
            "inliers": c["inliers"],
            "good": c["good"],
            "quad": [[round(float(x), 1), round(float(y), 1)] for x, y in quad],
            "center": [round(float(cx), 1), round(float(cy), 1)],
            "box": [round(float(xs.min()), 1), round(float(ys.min()), 1),
                    round(float(xs.max()), 1), round(float(ys.max()), 1)],
            "angle": round(float(ang), 1),
        })
    out.sort(key=lambda c: (c["center"][1], c["center"][0]))
    return out


# ---------------- 文件收集 ----------------
def collect_photos(paths, recursive=False):
    files = []
    for p in paths:
        if os.path.isdir(p):
            if recursive:
                for root, _, fs in os.walk(p):
                    for f in sorted(fs):
                        if f.lower().endswith(IMG_EXTS):
                            files.append(os.path.join(root, f))
            else:
                for f in sorted(os.listdir(p)):
                    fp = os.path.join(p, f)
                    if os.path.isfile(fp) and f.lower().endswith(IMG_EXTS):
                        files.append(fp)
        elif os.path.isfile(p):
            files.append(p)
        else:
            print("跳过（不存在）:", p)
    return files


# ---------------- 结果 / 核对表 ----------------
def load_result(path):
    if os.path.exists(path):
        try:
            d = json.load(open(path, encoding="utf-8"))
            if isinstance(d.get("photos"), dict):
                return d
        except Exception as e:
            print("已有结果文件无法解析，将重建:", e)
    return {"version": 1, "updated": "", "photos": {}}


def save_result(res, path):
    res["updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def build_report(res, meta, ids, report_path, label="Polly"):
    photos = res["photos"]
    hits = {cid: [] for cid in ids}
    dup_in_photo = []
    for key, p in photos.items():
        seen = {}
        for c in p.get("cards", []):
            cid = c["id"]
            hits.setdefault(cid, []).append(os.path.basename(key))
            seen[cid] = seen.get(cid, 0) + 1
        for cid, n in seen.items():
            if n > 1:
                dup_in_photo.append((os.path.basename(key), cid, n))

    found = [cid for cid in ids if hits.get(cid)]
    missing = [cid for cid in ids if not hits.get(cid)]

    def nm(cid):
        m = meta.get(cid, {})
        return m.get("name_cn", cid)

    lines = []
    lines.append(f"# {label} 塔罗牌 照片核对表\n")
    lines.append(f"- 更新时间：{res.get('updated', '')}")
    lines.append(f"- 照片数：{len(photos)}")
    lines.append(f"- 已识别到：**{len(found)} / 78** 张牌")
    lines.append(f"- 未识别到：**{len(missing)}** 张\n")

    if photos:
        lines.append("## 每张照片识别结果\n")
        lines.append("| 照片 | 识别到的牌 |")
        lines.append("|---|---|")
        for key in sorted(photos):
            p = photos[key]
            cs = p.get("cards", [])
            if cs:
                s = "、".join(f"{nm(c['id'])}（{c['inliers']}）" for c in cs)
            else:
                s = "（未识别到）"
            lines.append(f"| {os.path.basename(key)} | {s} |")
        lines.append("")

    lines.append("## 78 张牌核对\n")
    lines.append("| # | 牌名 | 状态 | 出现次数 | 出现照片 |")
    lines.append("|---|---|---|---|---|")
    for i, cid in enumerate(ids, 1):
        hs = hits.get(cid, [])
        status = "✅" if hs else "❌ 未拍到"
        lines.append(f"| {i} | {nm(cid)} | {status} | {len(hs)} | {'、'.join(hs[:6])}{'…' if len(hs) > 6 else ''} |")
    lines.append("")

    if missing:
        lines.append("## 未拍到的牌\n")
        lines.append("、".join(nm(c) for c in missing) + "\n")
    if dup_in_photo:
        lines.append("## 同一张照片里重复出现的牌\n")
        for fn, cid, n in dup_in_photo:
            lines.append(f"- {fn}：{nm(cid)} × {n}")
        lines.append("")

    open(report_path, "w", encoding="utf-8").write("\n".join(lines))
    return found, missing


def draw_debug(bgr, cards, meta, out_path):
    img = bgr.copy()
    for c in cards:
        q = np.int32(c["quad"]).reshape(-1, 1, 2)
        cv2.polylines(img, [q], True, (0, 200, 0), 4)
        x, y = int(c["box"][0]), int(c["box"][1])
        label = c["id"]
        cv2.putText(img, label, (x, max(24, y - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 200, 0), 2, cv2.LINE_AA)
    cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tofile(out_path)


def main():
    ap = argparse.ArgumentParser(description="识别塔罗牌照片（SIFT 特征匹配，非 AI、不联网）")
    ap.add_argument("paths", nargs="*", help="照片文件或文件夹")
    ap.add_argument("--templates", choices=["polly", "rws"], default="polly",
                    help="模板套牌：polly=朵朵窝 Polly 牌面（默认，实体牌）；rws=1909 韦特牌面")
    ap.add_argument("-r", "--recursive", action="store_true", help="递归子文件夹")
    ap.add_argument("-o", "--out", default=RESULT_PATH, help="结果 JSON 路径")
    ap.add_argument("--report", default=REPORT_PATH, help="核对表 Markdown 路径")
    ap.add_argument("--debug", default="", help="输出画框标注图的目录")
    ap.add_argument("--no-merge", action="store_true", help="不合并已有结果，只保留本次")
    ap.add_argument("--report-only", action="store_true", help="不识别，只按已有结果生成核对表")
    ap.add_argument("--min-inliers", type=int, default=20, help="RANSAC 内点下限（默认 20）")
    ap.add_argument("--max-dim", type=int, default=1600, help="识别前缩放的最长边上限（默认 1600）")
    args = ap.parse_args()

    meta, ids = card_meta()
    res = load_result(args.out) if not args.no_merge else {"version": 1, "updated": "", "photos": {}}

    if not args.report_only:
        if not args.paths:
            ap.error("请提供照片文件或文件夹（或用 --report-only 只出核对表）")
        files = collect_photos(args.paths, args.recursive)
        if not files:
            print("没有找到图片文件")
            sys.exit(1)
        templates_dir = resolve_templates_dir(args.templates)
        t0 = time.time()
        print(f"加载 {args.templates} 牌面模板（SIFT）：{templates_dir} …")
        templates, _ = build_templates(templates_dir)
        sift_q = cv2.SIFT_create(nfeatures=2000, contrastThreshold=0.03)
        print(f"模板 {len(templates)} 个（含宽图拆幅），用时 {time.time() - t0:.1f}s\n")

        if args.debug:
            os.makedirs(args.debug, exist_ok=True)

        for i, f in enumerate(files, 1):
            key = os.path.abspath(f)
            t1 = time.time()
            try:
                bgr = imread_bgr(f)
            except Exception as e:
                print(f"[{i}/{len(files)}] 读取失败 {os.path.basename(f)}: {e}")
                continue
            cards = find_cards(bgr, templates, sift_q, min_inliers=args.min_inliers, max_dim=args.max_dim)
            el = round(time.time() - t1, 2)
            h, w = bgr.shape[:2]
            res["photos"][key] = {
                "file": key, "size": [w, h], "elapsed_sec": el, "cards": cards,
                "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            def _tag(c):
                a = abs(c["angle"])
                if a < 45:
                    ori = "正"
                elif a > 135:
                    ori = "倒"
                else:
                    ori = "%.0f°" % c["angle"]
                return "%s(%d,%s)" % (meta[c["id"]]["name_cn"], c["inliers"], ori)

            show = "、".join(_tag(c) for c in cards) or "未识别到"
            print(f"[{i}/{len(files)}] {os.path.basename(f)}  {w}×{h}  {el}s  →  {show}")
            if args.debug and cards:
                draw_debug(bgr, cards, meta, os.path.join(args.debug, os.path.splitext(os.path.basename(f))[0] + "_标注.jpg"))
            save_result(res, args.out)  # 每张落盘，防止中途中断
        print()
        save_result(res, args.out)

    label = "Polly" if args.templates == "polly" else "韦特"
    found, missing = build_report(res, meta, ids, args.report, label=label)
    print(f"结果 JSON：{args.out}")
    print(f"核对表   ：{args.report}")
    print(f"已识别 {len(found)}/78 张牌" + (f"；未拍到：{'、'.join(meta[c]['name_cn'] for c in missing)}" if missing else "；已集齐 78 张"))


if __name__ == "__main__":
    main()
