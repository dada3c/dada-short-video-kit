#!/usr/bin/env python3
"""人眼複核出圖：把成品的第一幀跟每頁各抽一幀排成一張對照表。

用法：
  python3 scripts/frame_check.py <專案代號>

機器驗得了規格，驗不了「這一頁的畫面跟這一段旁白對不對得上」。
所以最後一定要有一步是「人（或 AI 用讀圖）真的把圖打開看」：
  1. 第一幀：只看這一格，答得出「這是什麼、為什麼要看下去」嗎？答不出來＝開場沒過。
  2. 對照表：每頁畫面對得上旁白嗎？字幕位置一致嗎？有沒有被切字？
"""
import os, sys, glob, subprocess, argparse
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p]).strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    a = ap.parse_args()
    proj = os.path.join(ROOT, "projects", a.code)
    video = next((os.path.join(proj, f) for f in ("final_with_cover.mp4", "final.mp4", "video.mp4")
                  if os.path.exists(os.path.join(proj, f))), None)
    if not video:
        sys.exit(f"{proj} 裡沒有影片")
    rev = os.path.join(proj, "review")
    os.makedirs(rev, exist_ok=True)

    first = os.path.join(rev, "first_frame.png")
    subprocess.run(["ffmpeg", "-y", "-i", video, "-frames:v", "1", first],
                   check=True, capture_output=True)

    clips = sorted(glob.glob(os.path.join(proj, "temp", "clip_*.mp4")))
    offset = dur(os.path.join(proj, "temp", "cover.mp4")) if os.path.exists(
        os.path.join(proj, "temp", "cover.mp4")) and "cover" in os.path.basename(video) else 0.0
    shots, t = [], offset
    for c in clips:
        d = dur(c)
        mid = t + d / 2
        p = os.path.join(rev, f"shot_{len(shots)+1:02d}.png")
        subprocess.run(["ffmpeg", "-y", "-ss", f"{mid:.2f}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=360:-1", p], check=True, capture_output=True)
        shots.append((p, len(shots) + 1, mid))
        t += d

    ims = [Image.open(p) for p, _, _ in shots]
    cols = min(4, len(ims)) or 1
    rows = (len(ims) + cols - 1) // cols
    w, h = ims[0].size
    sheet = Image.new("RGB", (cols * w, rows * (h + 34)), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(os.path.expanduser("~/Library/Fonts/jf-openhuninn-2.1.ttf"), 22)
    except Exception:
        f = ImageFont.load_default()
    for i, (im, (_, n, sec)) in enumerate(zip(ims, shots)):
        x, y = (i % cols) * w, (i // cols) * (h + 34)
        sheet.paste(im, (x, y + 34))
        d.text((x + 8, y + 6), f"第 {n} 頁 / {sec:.1f} 秒", fill=(20, 20, 20), font=f)
    sheet_p = os.path.join(rev, "contact_sheet.jpg")
    sheet.save(sheet_p, quality=88)
    print(f"→ {first}\n→ {sheet_p}\n\n這兩張一定要真的打開看過再交片。")

if __name__ == "__main__":
    main()
