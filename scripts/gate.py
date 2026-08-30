#!/usr/bin/env python3
"""機械閘門：把「做完才發現、只能重做」的錯誤，擋在花時間之前。

用法：
  python3 scripts/gate.py <專案代號> plan     # 錄音前跑（零成本、零依賴）
  python3 scripts/gate.py <專案代號> render   # 交片前跑

原則：剪片不要靠記憶，靠檢查表擋。
下面每一條都是真的踩過、而且「事後才發現就得整支重做」的坑。
"""
import os, sys, json, glob, subprocess, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMITS = {"threads": 60, "ig_reels": 90, "fb_reels": 90}

def probe(path, stream, keys):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", stream,
        "-show_entries", keys, "-of", "default=noprint_wrappers=1:nokey=1", path]).decode().split()
    return out

def dw(s):
    return sum(0.5 if ord(c) <= 0xff else 1 for c in s)

def gate_plan(code):
    src = os.path.join(ROOT, "assets", code)
    bad, warn = [], []
    npath = os.path.join(src, "narration.json")
    if not os.path.exists(npath):
        return [f"缺 {npath}（旁白稿，一段一字串的陣列）"], []
    narr = json.load(open(npath, encoding="utf-8"))
    bgs = sorted(glob.glob(os.path.join(src, "[0-9][0-9]_bg.*")))
    # 用「段號」去重，不是數檔案——同一段可能有 slide_01.m4a 跟 slide_01.aiff 兩種格式，
    # 數檔案會誤判成段數不一致（2026-08-31 實跑抓到）
    auds = {os.path.basename(f).split(".")[0]
            for f in glob.glob(os.path.join(src, "audio", "slide_*")) if ".ready." not in f}

    # G-1 段數三方一致 —— 不一致的話第 2 頁之後全部音畫錯位
    if len(narr) != len(bgs):
        bad.append(f"G-1 旁白 {len(narr)} 段 ≠ 背景圖 {len(bgs)} 張")
    if auds and len(auds) != len(narr):
        bad.append(f"G-1 旁白 {len(narr)} 段 ≠ 錄音 {len(auds)} 段")
    # G-2 每段字數 —— 直式一頁 5-9 秒，25-60 字剛好；太長觀眾看不完就滑掉
    for i, t in enumerate(narr, 1):
        n = len(t)
        if not (20 <= n <= 70):
            warn.append(f"G-2 第 {i} 段 {n} 字（直式建議 25-60 字，一頁停 5-9 秒）")
    # G-3 字幕會不會爆框 —— 用最長的一句反推
    for i, t in enumerate(narr, 1):
        longest = max((dw(p) for p in t.replace("。", "，").split("，") if p), default=0)
        if longest > 16:
            warn.append(f"G-3 第 {i} 段有一句 {longest:.0f} 全形字寬，字幕會被切成兩行或縮很小，建議加標點斷句")
    # G-4 主角有沒有去背
    fgs = glob.glob(os.path.join(src, "[0-9][0-9]_fg.*"))
    cuts = glob.glob(os.path.join(src, "[0-9][0-9]_fg_cut.png"))
    if fgs and len(cuts) < len(fgs):
        warn.append(f"G-4 有 {len(fgs)} 張主角圖但只有 {len(cuts)} 張去背好的，先跑 cutout.py")
    if not fgs and not cuts:
        warn.append("G-4 完全沒有主角圖，影片只會有背景在動（可以，但少了視差的層次）")
    return bad, warn

def gate_render(code):
    proj = os.path.join(ROOT, "projects", code)
    video = next((os.path.join(proj, f) for f in ("final_with_cover.mp4", "final.mp4")
                  if os.path.exists(os.path.join(proj, f))), None)
    bad, warn = [], []
    if not video:
        return ["找不到成品（final.mp4 / final_with_cover.mp4）"], []
    w, h = probe(video, "v:0", "stream=width,height")[:2]
    dur = float(probe(video, "v:0", "format=duration")[0]) if False else float(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "default=noprint_wrappers=1:nokey=1", video]).strip())
    # G-5 解析度
    if (w, h) not in (("1080", "1920"), ("1920", "1080")):
        bad.append(f"G-5 解析度 {w}x{h} 不是 1080x1920 或 1920x1080")
    # G-6 音訊真的有東西 —— bitrate 低到不合理＝配音其實是空的
    try:
        br = int(probe(video, "a:0", "stream=bit_rate")[0])
        if br < 32000:
            bad.append(f"G-6 音訊 bitrate 只有 {br}，配音大概是空的")
    except Exception:
        bad.append("G-6 影片裡沒有音軌")
    # G-7 faststart —— 沒有的話線上播放要整支載完才動
    head = open(video, "rb").read(4096)
    if b"moov" not in head:
        bad.append("G-7 缺 faststart（moov 不在檔頭），線上播放會卡")
    # G-8 平台片長
    for p, lim in LIMITS.items():
        if dur > lim:
            warn.append(f"G-8 片長 {dur:.1f} 秒超過 {p} 的 {lim} 秒上限")
    # G-9 字幕沒有超出片長
    srt = os.path.join(proj, "subtitles.srt")
    if os.path.exists(srt):
        last = [l for l in open(srt, encoding="utf-8-sig") if "-->" in l][-1]
        t = last.split("-->")[1].strip().replace(",", ".")
        hh, mm, ss = t.split(":")
        end = int(hh) * 3600 + int(mm) * 60 + float(ss)
        if end > dur + 1.0:
            bad.append(f"G-9 字幕最後一句在 {end:.1f} 秒、影片只有 {dur:.1f} 秒（字幕漂移了）")
    else:
        warn.append("G-9 沒有 subtitles.srt")
    # G-10 有沒有做人眼複核
    if not os.path.exists(os.path.join(proj, "review", "contact_sheet.jpg")):
        warn.append("G-10 還沒跑 frame_check.py，沒有人真的看過每一頁")
    return bad, warn

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    ap.add_argument("stage", choices=["plan", "render"])
    a = ap.parse_args()
    bad, warn = (gate_plan if a.stage == "plan" else gate_render)(a.code)
    for w in warn:
        print(f"  提醒  {w}")
    for b in bad:
        print(f"  ✗ 擋下 {b}")
    if bad:
        sys.exit(f"\n{a.stage} 閘門沒過（{len(bad)} 條）——先修這些再往下，不然做完要整支重來。")
    print(f"\n{a.stage} 閘門通過" + (f"（{len(warn)} 條提醒，可自行判斷）" if warn else ""))

if __name__ == "__main__":
    main()
