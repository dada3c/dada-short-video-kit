#!/usr/bin/env python3
"""封面幀：在影片最前面接一張 0.6 秒的「大字標題卡」。

用法：
  python3 scripts/cover.py <專案代號> --hook "八個字以內的鉤子" [--sub "副標一行"] [--from 01]

為什麼要做這個：FB／IG 是拿「影片的第一幀」當牆上的縮圖。
第一幀如果是漸入的黑畫面或沒有重點的背景，觀眾滑過去根本不知道這支在講什麼。
接一張大字卡，牆上就變成一張有標題的封面，而觀眾看片時只是閃過 0.6 秒。

規則：鉤子 ≤ 8 個全形字（太長字就小，滑手機看不到）；
字放在畫面 18%～55% 高之間（上下都會被平台 UI 蓋）。
"""
import os, sys, glob, subprocess, argparse
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORANGE = (255, 138, 61)

def pick_font(size):
    for p in (os.path.expanduser("~/Library/Fonts/jf-openhuninn-2.1.ttf"),
              "/System/Library/Fonts/PingFang.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    sys.exit("找不到中文字型（jf 粉圓或 PingFang）")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    ap.add_argument("--hook", required=True, help="大字鉤子，≤8 個全形字")
    ap.add_argument("--sub", default="", help="副標（可省略）")
    ap.add_argument("--from", dest="frm", default="01", help="用第幾頁的背景當底圖")
    ap.add_argument("--hold", type=float, default=0.6, help="封面停留秒數")
    a = ap.parse_args()

    if len(a.hook) > 8:
        print(f"⚠️ 鉤子 {len(a.hook)} 字，超過 8 字會變小、手機上看不清楚")
    src = os.path.join(ROOT, "assets", a.code)
    proj = os.path.join(ROOT, "projects", a.code)
    video = os.path.join(proj, "final.mp4")
    if not os.path.exists(video):
        sys.exit(f"找不到 {video}（先跑完 subtitles.py）")
    bgs = sorted(glob.glob(os.path.join(src, f"{a.frm}_bg.*")))
    if not bgs:
        sys.exit(f"找不到 {a.frm}_bg.*")

    W, H = [int(x) for x in subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0:s=x", video]).decode().strip().split("x")[:2]]

    img = Image.open(bgs[0]).convert("RGB")
    scale = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img = img.crop(((img.width - W) // 2, (img.height - H) // 2,
                    (img.width - W) // 2 + W, (img.height - H) // 2 + H))
    # 壓一層暗罩讓白字讀得到
    img = Image.blend(img, Image.new("RGB", (W, H), (8, 10, 30)), 0.45)
    d = ImageDraw.Draw(img)

    n = max(1, len(a.hook))
    size = int(min(W * 0.86 / n, H * 0.16))
    f = pick_font(size)
    bb = d.textbbox((0, 0), a.hook, font=f, stroke_width=max(4, size // 14))
    x, y = (W - (bb[2] - bb[0])) // 2, int(H * 0.30)
    d.text((x, y), a.hook, font=f, fill=(255, 255, 255),
           stroke_width=max(4, size // 14), stroke_fill=(0, 0, 0))
    if a.sub:
        fs = pick_font(int(size * 0.32))
        bb2 = d.textbbox((0, 0), a.sub, font=fs, stroke_width=3)
        d.text(((W - (bb2[2] - bb2[0])) // 2, y + (bb[3] - bb[1]) + int(H * 0.03)),
               a.sub, font=fs, fill=ORANGE, stroke_width=3, stroke_fill=(0, 0, 0))
    cover_png = os.path.join(proj, "cover.png")
    img.save(cover_png)

    tmp = os.path.join(proj, "temp")
    cover_mp4 = os.path.join(tmp, "cover.mp4")
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-t", str(a.hold), "-i", cover_png,
                    "-f", "lavfi", "-t", str(a.hold), "-i", "anullsrc=r=48000:cl=mono",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-ar", "48000", "-s", f"{W}x{H}", cover_mp4],
                   check=True, capture_output=True)
    out = os.path.join(proj, "final_with_cover.mp4")
    subprocess.run(["ffmpeg", "-y", "-i", cover_mp4, "-i", video, "-filter_complex",
                    "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
                    "-map", "[v]", "-map", "[a]", "-movflags", "+faststart", out],
                   check=True, capture_output=True)
    print(f"→ {cover_png}\n→ {out}  ← 拿這支去發（第一幀就是封面）")
    print("⚠️ 片長多了 %.1f 秒，記得算進平台上限（Threads 影片上限 60 秒）" % a.hold)

if __name__ == "__main__":
    main()
