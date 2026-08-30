#!/usr/bin/env python3
"""旁白錄音前處理：把你手機／QuickTime 錄的原始檔，整理成產線吃得下的統一規格。

用法：
  python3 scripts/prep_audio.py <專案代號>

讀：assets/<專案代號>/audio/slide_01.(m4a|mp3|wav|aiff|caf) …
寫：assets/<專案代號>/audio/slide_01.ready.mp3 …（48kHz、單聲道、音量正規化、尾端補 0.5 秒）

為什麼要這一步：
  ・取樣率統一 48kHz —— 混用取樣率是後面音畫錯位最常見的原因
  ・音量正規化 —— 每段錄音大小聲不一，觀眾要一直調音量
  ・尾端補 0.5 秒靜音 —— 每頁講完留一口氣，畫面不會切太急
  ・之後的組裝與字幕「只認 .ready.mp3」，原始錄音永遠保留不被覆蓋
"""
import os, sys, glob, subprocess, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAIL = 0.5

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p]).strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    a = ap.parse_args()
    adir = os.path.join(ROOT, "assets", a.code, "audio")
    if not os.path.isdir(adir):
        sys.exit(f"找不到 {adir}／請把錄好的旁白放這裡，檔名 slide_01.m4a、slide_02.m4a…")

    srcs = []
    for f in sorted(os.listdir(adir)):
        base, ext = os.path.splitext(f)
        if base.startswith("slide_") and not base.endswith(".ready") and ext.lower() in (
                ".m4a", ".mp3", ".wav", ".aiff", ".aif", ".caf", ".aac"):
            srcs.append(os.path.join(adir, f))
    if not srcs:
        sys.exit(f"{adir} 裡沒有 slide_NN.* 的錄音檔")

    for s in srcs:
        nn = os.path.basename(s).split(".")[0].replace("slide_", "")
        out = os.path.join(adir, f"slide_{nn}.ready.mp3")
        subprocess.run(["ffmpeg", "-y", "-i", s, "-ac", "1", "-ar", "48000",
                        "-af", f"dynaudnorm=f=200:g=5,apad=pad_dur={TAIL}",
                        "-b:a", "192k", out],
                       check=True, capture_output=True)
        print(f"  slide_{nn}: {dur(s):5.2f}s → {dur(out):5.2f}s  {os.path.basename(out)}")
    print(f"\n{len(srcs)} 段處理完成。下一步：python3 scripts/assemble.py {a.code}")

if __name__ == "__main__":
    main()
