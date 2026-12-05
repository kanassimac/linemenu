#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
花蓮靈糧堂 電子週報工具（在 Claude Project 環境中執行）

子指令
  images    壓縮使用者上傳的 DM 圖片，保留使用者取的檔名
  finalize  檢查週報 HTML、輸出核對表、把 index.html 與新圖放到輸出資料夾

用法
  python3 bulletin_tools.py images --rename "IMG_4821.png=2026-浪子回頭招募"
  python3 bulletin_tools.py finalize --html /home/claude/build/index.html \
          --existing /home/claude/build/existing_images.txt
"""
import argparse
import html
import json
import re
import sys
import unicodedata
import shutil
from pathlib import Path
from urllib.parse import unquote

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("缺少 Pillow，請先執行：pip install pillow --break-system-packages")

# ===== 設定 =====
MAX_WIDTH = 1200                 # 手機 3 倍解析度約 1200px 已足夠
JPEG_QUALITY = 80
DEFAULT_UPLOADS = "/mnt/user-data/uploads"
DEFAULT_BUILD = "/home/claude/build"
DEFAULT_OUTPUTS = "/mnt/user-data/outputs"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
FORBIDDEN_CHARS = set(" #?%&/\\\"'<>")          # 會讓網址斷掉的字元
NAME_PATTERN = re.compile(r"^20\d{2}-\S+$")      # 年份-活動名稱
UPLOAD_PREFIX = re.compile(r"^[0-9a-f]{8}-")     # 上傳時系統可能加上的 8 碼前綴
HTML_NAME = re.compile(r"^index\.html$")
PLACEHOLDERS = ["{{", "}}", "待補", "待確認", "TODO", "PLACEHOLDER", "XXX"]
# 固定按鈕（每週都有，不需使用者指定）
FIXED_LINKS = {
    "https://liff.line.me/2007843015-NEr42O8P": "奉獻回報表（固定）",
    "https://liff.line.me/2007843015-fXuocgGs": "線上奉獻（固定）",
    "https://line.me/ti/g/n-BP4caNxM": "靈糧午餐群組（固定）",
}


def nfc_s(x: str) -> str:
    return unicodedata.normalize("NFC", x)


def load_existing(path) -> dict:
    """讀線上 images 清單：每行「檔名<TAB>sha」，sha 可省略"""
    if not path or not Path(path).exists():
        return {}
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            name, _, sha = line.strip().partition("\t")
            out[nfc_s(name.strip())] = sha.strip()
    return out


def git_blob_sha(data: bytes) -> str:
    """與 GitHub API 回傳的 sha 相同算法，用來判斷圖片是否和線上一樣"""
    import hashlib
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def clean_stem(filename: str) -> str:
    """去掉系統前綴、統一 Unicode 正規化，回傳不含副檔名的檔名"""
    stem = Path(filename).stem
    stem = UPLOAD_PREFIX.sub("", stem)
    return unicodedata.normalize("NFC", stem).strip()


def compress(src: Path, dst: Path) -> tuple:
    """壓縮成 JPEG：校正方向、透明底轉白底、限寬、移除中繼資料"""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)          # 依 EXIF 旋轉，避免手機照片躺平
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])     # 透明處補白，不補黑
            im = bg
        else:
            im = im.convert("RGB")
        orig = im.size
        if im.width > MAX_WIDTH:
            h = round(im.height * MAX_WIDTH / im.width)
            im = im.resize((MAX_WIDTH, h), Image.LANCZOS)
        # 不傳 exif 參數 → 不寫入任何中繼資料
        im.save(dst, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        return orig, im.size


def cmd_images(args) -> int:
    uploads = Path(args.uploads)
    out_dir = Path(args.build) / "images"
    out_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in uploads.iterdir()
                   if p.is_file() and p.suffix.lower() in IMAGE_EXT)
    if not files:
        print("沒有找到圖片檔（PDF 不會被當成 DM 處理）。")
        return 0

    rows, errors, seen = [], 0, {}
    # Claude 依活動標題指定的新檔名：原檔名=新名稱
    existing = load_existing(args.existing)
    rename = {}
    for r in args.rename or []:
        if "=" not in r:
            sys.exit(f"--rename 格式錯誤：{r}（應為 原檔名=新名稱）")
        k, v = r.split("=", 1)
        rename[nfc_s(k.strip())] = nfc_s(Path(v.strip()).stem if v.strip().lower().endswith(tuple(IMAGE_EXT)) else v.strip())

    for f in files:
        stem = clean_stem(f.name)
        stem = rename.get(nfc_s(f.name), rename.get(stem, stem))
        note = []
        bad = sorted(c for c in set(stem) if c in FORBIDDEN_CHARS)
        if bad:
            rows.append((f.name, "（略過）", "", "錯誤：檔名含不允許字元 " + " ".join(repr(c) for c in bad)))
            errors += 1
            continue
        if stem in seen:
            rows.append((f.name, "（略過）", "", f"錯誤：與 {seen[stem]} 產生相同檔名"))
            errors += 1
            continue
        seen[stem] = f.name
        if not NAME_PATTERN.match(stem):
            note.append("提醒：檔名不是「年份-活動名稱」格式")
        out_name = stem + ".jpg"
        try:
            orig, new = compress(f, out_dir / out_name)
            # 線上已有同名檔但內容不同 → 視為改版，自動改用 -2、-3…，絕不覆蓋舊圖
            data = (out_dir / out_name).read_bytes()
            if out_name in existing and existing[out_name] and existing[out_name] != git_blob_sha(data):
                k = 2
                while f"{stem}-{k}.jpg" in existing or (out_dir / f"{stem}-{k}.jpg").exists():
                    k += 1
                (out_dir / out_name).rename(out_dir / f"{stem}-{k}.jpg")
                out_name = f"{stem}-{k}.jpg"
                note.append("與線上同名舊圖不同，已改名")
            elif out_name in existing:
                note.append("與線上相同，沿用線上檔案")
        except Exception as e:  # HEIC 等格式 Pillow 無法開啟
            rows.append((f.name, "（略過）", "", f"錯誤：無法開啟圖片（{e.__class__.__name__}），請轉成 JPG 或 PNG 再上傳"))
            errors += 1
            continue
        kb = (out_dir / out_name).stat().st_size / 1024
        rows.append((f.name, f"images/{out_name}",
                     f"{orig[0]}×{orig[1]} → {new[0]}×{new[1]}，{kb:.0f}KB",
                     "；".join(note) or "OK"))

    print("| 上傳檔名 | 週報引用路徑 | 尺寸與大小 | 狀態 |")
    print("|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    (Path(args.build) / "images_manifest.json").write_text(
        json.dumps([dict(zip(["upload", "path", "size", "status"], r)) for r in rows],
                   ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if errors else 0


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def ministry_checklist(doc: str) -> list:
    """解析「事工消息」區塊，回傳每個項目的圖片與按鈕"""
    m = re.search(r'acc-title">事工消息</div>(.*?)(?=<div class="section">|\Z)', doc, re.S)
    if not m:
        return []
    parts = re.split(r'<p class="sub-hd">', m.group(1))[1:]
    items = []
    for p in parts:
        title = strip_tags(p.split("</p>", 1)[0])
        imgs = [unquote(s) for s in re.findall(r'<img[^>]+src="([^"]+)"', p)]
        btns = [(href, strip_tags(text)) for href, text in
                re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', p, re.S)]
        items.append((title, imgs, btns))
    return items


def cmd_finalize(args) -> int:
    html_path = Path(args.html)
    build = Path(args.build)
    img_dir = build / "images"
    errors, warns = [], []

    if not HTML_NAME.match(html_path.name):
        errors.append(f"HTML 檔名必須是 index.html，目前是 {html_path.name}")
    doc = html_path.read_text(encoding="utf-8")

    # 1. 不得內嵌圖片
    if "data:image" in doc:
        errors.append("HTML 內仍有 base64 內嵌圖片（data:image），請改成 images/ 路徑")

    # 2. 結構檢查
    n_acc = doc.count('class="acc-title"')
    if n_acc != 10:
        warns.append(f"摺疊區塊數量為 {n_acc}，預期 10")
    for ph in PLACEHOLDERS:
        if ph in doc:
            warns.append(f"發現疑似未填的佔位文字：{ph}")

    # 3. 圖片路徑檢查
    existing = load_existing(args.existing)
    srcs = [unicodedata.normalize("NFC", unquote(s))
            for s in re.findall(r'<img[^>]+src="([^"]+)"', doc)]
    new_imgs, img_status = [], {}
    for s in srcs:
        if s.startswith(("http://", "https://")):
            img_status[s] = "外部網址"
            warns.append(f"圖片使用外部網址：{s}")
            continue
        if not s.startswith("images/"):
            img_status[s] = "錯誤"
            errors.append(f"圖片路徑必須以 images/ 開頭：{s}")
            continue
        name = s[len("images/"):]
        if any(c in FORBIDDEN_CHARS for c in name):
            errors.append(f"圖片檔名含不允許字元：{name}")
        if (img_dir / name).exists() and name in existing:
            # 線上已有同名檔：不打包，避免網頁上傳時覆蓋舊 DM
            img_status[s] = "與線上相同，沿用（不重複輸出）"
        elif (img_dir / name).exists():
            img_status[s] = "本期新圖"
            new_imgs.append(name)
        elif name in existing:
            img_status[s] = "沿用（線上已存在）"
        elif args.existing:
            img_status[s] = "缺圖"
            errors.append(f"找不到圖片：{name}（不在本期上傳，也不在線上 images/）")
        else:
            img_status[s] = "沿用（未驗證）"
            warns.append(f"未提供線上圖片清單，無法確認沿用圖存在：{name}")

    used = set(new_imgs) | {s[len("images/"):] for s in srcs if s.startswith("images/")}
    unused = sorted({p.name for p in img_dir.glob("*.jpg")} - used) if img_dir.exists() else []
    for u in unused:
        warns.append(f"本期壓縮了但 HTML 沒有使用的圖片（不會打包）：{u}")

    # 4. 核對表
    print("## 事工消息核對表\n")
    print("| 編號 | 事工項目 | 圖片 | 圖片來源 | 按鈕 | 連結 |")
    print("|---|---|---|---|---|---|")
    for i, (title, imgs, btns) in enumerate(ministry_checklist(doc), 1):
        img_txt = "<br>".join(imgs) or "無"
        src_txt = "<br>".join(img_status.get(x, "") for x in imgs) or "無"
        btn_txt = "<br>".join(t for _, t in btns) or "無"
        link_txt = "<br>".join(FIXED_LINKS.get(h, h) for h, _ in btns) or "無"
        print(f"| {i} | {title} | {img_txt} | {src_txt} | {btn_txt} | {link_txt} |")

    print("\n## 全部按鈕\n")
    print("| 按鈕文字 | 連結 | 類型 |")
    print("|---|---|---|")
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', doc, re.S):
        kind = "固定" if href in FIXED_LINKS else "本期指定"
        print(f"| {strip_tags(text)} | {href} | {kind} |")

    if warns:
        print("\n## 提醒\n")
        for w in warns:
            print(f"- {w}")
    if errors:
        print("\n## 錯誤（未打包）\n")
        for e in errors:
            print(f"- {e}")
        return 1

    # 5. 輸出：index.html 與本期新圖分開放，方便逐一下載
    out_dir = Path(args.outputs)
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(html_path, out_dir / html_path.name)
    for name in sorted(set(new_imgs)):
        shutil.copyfile(img_dir / name, out_dir / name)
    print(f"\n已輸出到 {out_dir}：index.html，新圖 {len(set(new_imgs))} 張")
    for name in sorted(set(new_imgs)):
        print(f"  {name}  → 放進本機 repo 的 images 資料夾")
    return 0


def main():
    ap = argparse.ArgumentParser(description="電子週報工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("images", help="壓縮上傳的 DM 圖片")
    a.add_argument("--uploads", default=DEFAULT_UPLOADS)
    a.add_argument("--build", default=DEFAULT_BUILD)
    a.add_argument("--existing", help="線上 images 清單（檔名<TAB>sha）")
    a.add_argument("--rename", action="append", help="原檔名=新名稱，可重複使用")

    b = sub.add_parser("finalize", help="檢查 HTML 並打包")
    b.add_argument("--html", required=True)
    b.add_argument("--build", default=DEFAULT_BUILD)
    b.add_argument("--existing", help="線上 images 資料夾既有檔名清單（一行一個）")
    b.add_argument("--outputs", default=DEFAULT_OUTPUTS)

    args = ap.parse_args()
    sys.exit(cmd_images(args) if args.cmd == "images" else cmd_finalize(args))


if __name__ == "__main__":
    main()
