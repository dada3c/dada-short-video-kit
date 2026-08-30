#!/usr/bin/env python3
"""分層組裝：背景 ＋ 去背主角 ＋ 你的旁白錄音 → 一支有視差動態的影片。

用法：
  python3 scripts/assemble.py <專案代號>              # 直式 1080x1920（IG Reels / FB Reels / Threads）
  python3 scripts/assemble.py <專案代號> --landscape  # 橫式 1920x1080（YouTube / 部落格嵌入）

讀：assets/<專案代號>/
      01_bg.png       ← 背景圖（不放主角）
      01_fg_cut.png   ← 去背主角（cutout.py 產的；沒有就只有背景動）
      audio/slide_01.m4a|mp3|wav|aiff  ← 你自己錄的第 1 段旁白
      （02、03… 依此類推，段數要跟旁白稿一致）
寫：projects/<專案代號>/temp/clip_NN.mp4 ＋ projects/<專案代號>/video.mp4

動態設計（重點觀念）：
  ・背景：極慢推近（1.0→1.06）＋ 微幅水平漂移 → 有景深
  ・主角：呼吸縮放（±2%）＋ 上下浮動 → 有生命感
  ・兩層動的方向與速度「刻意不一樣」，這才叫視差；整張圖一起放大是投影片不是影片
  ・每頁前後 0.4 秒淡入淡出當柔和轉場
  ・每個 clip 的長度 ＝ 該段旁白錄音的長度（字幕零漂移就靠這個）
"""
import os, sys, glob, math, json, subprocess, argparse

FPS = 30
FADE = 0.4
BG_ZOOM = 0.06      # 背景在整段內推近 6%
FG_BREATH = 0.02    # 主角呼吸 ±2%
FG_FLOAT = 10       # 主角上下浮動的像素
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print("\n".join(p.stderr.strip().splitlines()[-12:]), file=sys.stderr)
        sys.exit(f"ffmpeg 失敗：{' '.join(cmd[:6])} …")

def dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path])
    return float(out.strip())

def find(base, names):
    for n in names:
        for ext in ("png", "jpg", "jpeg", "webp", "m4a", "mp3", "wav", "aiff", "aac"):
            p = os.path.join(base, f"{n}.{ext}")
            if os.path.exists(p):
                return p
    return None

def build_clip(bg, fg, audio, out, W, H, seconds, bg_zoom=BG_ZOOM,
               fg_breath=FG_BREATH, fg_float=FG_FLOAT):
    """一頁：背景推近 ＋ 主角呼吸浮動 ＋ 淡入淡出。"""
    d = seconds
    fade_out_at = max(0.0, d - FADE)
    # 背景：先鋪滿畫布，再逐格放大＋水平漂移後置中裁切
    bg_chain = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"scale=w='trunc({W}*(1+{bg_zoom}*t/{d:.3f})/2)*2':h=-2:eval=frame,"
        f"crop={W}:{H}:x='(iw-{W})/2+18*sin(2*PI*t/{max(6.0, d*2):.2f})':y='(ih-{H})/2'"
    )
    if fg and os.path.exists(fg):
        fw = int(W * (0.78 if H > W else 0.42))          # 主角佔畫面寬度
        fg_chain = (
            f"format=rgba,scale={fw}:-2,"
            f"scale=w='trunc({fw}*(1+{fg_breath}*sin(2*PI*t/6))/2)*2':h=-2:eval=frame"
        )
        filt = (
            f"[0:v]{bg_chain}[bg];[1:v]{fg_chain}[fg];"
            f"[bg][fg]overlay=x='(W-w)/2+{fg_float*0.6:.1f}*sin(2*PI*t/9)':y='(H-h)/2+{fg_float}*sin(2*PI*t/5)':format=auto,"
            f"fade=t=in:st=0:d={FADE},fade=t=out:st={fade_out_at:.3f}:d={FADE},format=yuv420p[v]"
        )
        inputs = ["-loop", "1", "-i", bg, "-loop", "1", "-i", fg, "-i", audio]
        amap = "2:a"
    else:
        filt = (f"[0:v]{bg_chain},fade=t=in:st=0:d={FADE},"
                f"fade=t=out:st={fade_out_at:.3f}:d={FADE},format=yuv420p[v]")
        inputs = ["-loop", "1", "-i", bg, "-i", audio]
        amap = "1:a"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", filt,
         "-map", "[v]", "-map", amap, "-t", f"{d:.3f}", "-r", str(FPS),
         "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code", help="專案代號（assets/ 底下的資料夾名）")
    ap.add_argument("--landscape", action="store_true", help="橫式 1920x1080（預設直式 1080x1920）")
    ap.add_argument("--bg-zoom", type=float, default=BG_ZOOM, help=f"背景推近幅度，預設 {BG_ZOOM}")
    ap.add_argument("--fg-breath", type=float, default=FG_BREATH, help=f"主角呼吸幅度，預設 {FG_BREATH}")
    ap.add_argument("--fg-float", type=float, default=FG_FLOAT, help=f"主角浮動像素，預設 {FG_FLOAT}")
    ap.add_argument("--out-suffix", default="", help="輸出到 projects/<代號><後綴>/，用來做同素材的對照版")
    a = ap.parse_args()
    W, H = (1920, 1080) if a.landscape else (1080, 1920)

    src = os.path.join(ROOT, "assets", a.code)
    if not os.path.isdir(src):
        sys.exit(f"找不到素材資料夾：{src}")
    proj = os.path.join(ROOT, "projects", a.code + a.out_suffix)
    tmp = os.path.join(proj, "temp")
    os.makedirs(tmp, exist_ok=True)

    bgs = sorted(glob.glob(os.path.join(src, "[0-9][0-9]_bg.*")))
    if not bgs:
        sys.exit(f"{src} 裡找不到背景圖（檔名要長這樣：01_bg.png、02_bg.png…）")

    clips = []
    for i, bg in enumerate(bgs, 1):
        nn = f"{i:02d}"
        fg = find(src, [f"{nn}_fg_cut"])
        audio = find(os.path.join(src, "audio"), [f"slide_{nn}.ready", f"slide_{nn}"])
        if not audio:
            sys.exit(f"找不到 assets/{a.code}/audio/slide_{nn}.*（你自己錄的第 {i} 段旁白）")
        d = dur(audio)
        clip = os.path.join(tmp, f"clip_{nn}.mp4")
        build_clip(bg, fg, audio, clip, W, H, d, a.bg_zoom, a.fg_breath, a.fg_float)
        clips.append(clip)
        print(f"[{nn}] {d:5.2f}s  背景 {os.path.basename(bg)}"
              + (f" ＋主角 {os.path.basename(fg)}" if fg else "  （沒有去背主角，只有背景在動）"))

    listf = os.path.join(tmp, "concat.txt")
    with open(listf, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    out = os.path.join(proj, "video.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listf,
         "-c", "copy", "-movflags", "+faststart", out])
    total = sum(dur(c) for c in clips)
    print(f"\n→ {out}\n   {W}x{H}／{len(clips)} 頁／{total:.1f} 秒（還沒有字幕，下一步跑 subtitles.py）")

if __name__ == "__main__":
    main()
