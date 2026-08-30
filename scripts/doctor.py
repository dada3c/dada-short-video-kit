#!/usr/bin/env python3
"""環境健檢：上課前在家先跑這一支，全部綠燈再進教室。

用法：
  python3 scripts/doctor.py            # 只檢查
  python3 scripts/doctor.py --warmup   # 檢查 ＋ 預先下載兩個模型（約 1.8GB，一定要在家跑）

⚠️ 為什麼一定要在家跑 --warmup：
   去背模型約 340MB、語音辨識模型約 1.5GB，
   一整間教室同時下載會把網路塞死，現場沒有人跑得動。
"""
import os, sys, shutil, subprocess, argparse, tempfile

OK, NG = "✅", "❌"

def check(label, fn, fix):
    try:
        detail = fn()
        print(f"{OK} {label}：{detail}")
        return True
    except Exception as e:
        print(f"{NG} {label}：{str(e)[:80]}\n     解法 → {fix}")
        return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--warmup", action="store_true", help="順便把模型下載好")
    a = ap.parse_args()
    results = []

    results.append(check("Python", lambda: sys.version.split()[0] + "（3.9 以上就可以）",
                         "去 python.org 裝，或用 macOS 內建的 python3"))
    results.append(check("ffmpeg", lambda: subprocess.check_output(["ffmpeg", "-version"]).decode().splitlines()[0][:40],
                         "brew install ffmpeg"))
    results.append(check("ffprobe", lambda: subprocess.check_output(["ffprobe", "-version"]).decode().splitlines()[0][:40],
                         "跟著 ffmpeg 一起裝"))
    results.append(check("Pillow（畫封面用）", lambda: __import__("PIL").__version__,
                         "pip3 install --user pillow"))
    results.append(check("rembg（去背用）", lambda: __import__("rembg") and "已安裝",
                         "pip3 install --user rembg"))
    results.append(check("mlx-whisper（語音辨識用）",
                         lambda: shutil.which("mlx_whisper") or open_path(),
                         "pip3 install --user mlx-whisper（只支援 Apple Silicon 的 Mac）"))
    results.append(check("OpenCC（簡轉繁）", lambda: __import__("opencc") and "已安裝",
                         "pip3 install --user OpenCC"))

    font = os.path.exists(os.path.expanduser("~/Library/Fonts/jf-openhuninn-2.1.ttf"))
    print(f"{OK if font else '△'} 字幕字型：" + ("jf 粉圓已安裝" if font else
          "沒有 jf 粉圓，會自動改用系統的 PingFang TC（可以用，只是字形不同）"))

    if a.warmup:
        print("\n--- 預先下載模型（第一次會久，之後完全離線）---")
        try:
            from rembg import new_session, remove
            from PIL import Image
            new_session("u2net")
            remove(Image.new("RGB", (64, 64), (200, 120, 60)))
            print(f"{OK} 去背模型已就緒")
        except Exception as e:
            print(f"{NG} 去背模型下載失敗：{e}")
        try:
            with tempfile.TemporaryDirectory() as td:
                wav = os.path.join(td, "a.wav")
                subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                                "sine=frequency=440:duration=1", wav],
                               check=True, capture_output=True)
                mlx = shutil.which("mlx_whisper") or os.path.expanduser("~/Library/Python/3.9/bin/mlx_whisper")
                subprocess.run([mlx, wav, "--model", "mlx-community/whisper-large-v3-turbo",
                                "--language", "zh", "--output-dir", td],
                               check=True, capture_output=True)
            print(f"{OK} 語音辨識模型已就緒")
        except Exception as e:
            print(f"{NG} 語音辨識模型下載失敗：{str(e)[:120]}")

    bad = results.count(False)
    print("\n" + ("全部就緒，可以進教室 🎬" if not bad else f"還有 {bad} 項要處理，照上面的解法裝完再跑一次"))
    sys.exit(1 if bad else 0)

def open_path():
    p = os.path.expanduser("~/Library/Python/3.9/bin/mlx_whisper")
    if os.path.exists(p):
        return p
    raise RuntimeError("找不到 mlx_whisper")

if __name__ == "__main__":
    main()
