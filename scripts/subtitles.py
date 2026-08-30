#!/usr/bin/env python3
"""字幕：本機語音辨識抓「詞的時間戳」→ 但字幕文字用你的原稿 → 產 SRT → 燒進影片。

用法：
  python3 scripts/subtitles.py <專案代號>              # 直式（MarginV 壓在畫面 60% 高）
  python3 scripts/subtitles.py <專案代號> --landscape  # 橫式
  python3 scripts/subtitles.py <專案代號> --no-burn    # 只產 SRT 不燒

零漂移的三個關鍵（這是本課最重要的觀念之一）：
  1. 時間用「語音辨識的詞時間戳」，文字用「你的原稿」——
     辨識一定會聽錯字（同音、專有名詞），拿它當字幕文字就是把錯字燒死在影片上。
  2. 每頁的起始位移用「實際 clip 長度」累加，不是用「音檔長度＋猜的間隔」，
     後者每頁差 0.2 秒，第六頁就差超過一秒、字幕整個對不上。
  3. 辨識出來的簡體要先用 OpenCC 轉繁體再跟原稿比對，
     不然繁體稿會 100% 假失敗（這個坑踩過，很難查）。

字級規則（踩過的坑，別自己改小數字）：
  ・直式字幕「不可以貼底」：FB／IG Reels 底部約 20% 會被平台自己的 UI 蓋住
    → MarginV=115（約畫面 60% 高）
  ・jf 粉圓字面比 PingFang 寬，同樣字數要再降 1-2 級，否則左右爆框被切字
"""
import os, re, sys, json, glob, shutil, subprocess, argparse
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = "mlx-community/whisper-large-v3-turbo"
THRESH = 0.85
MAXW = 16          # 一行最多 16 個全形字寬

# ---------- 小工具 ----------
def mlx_bin():
    p = shutil.which("mlx_whisper") or os.path.expanduser("~/Library/Python/3.9/bin/mlx_whisper")
    if not os.path.exists(p):
        sys.exit("找不到 mlx_whisper：pip3 install --user mlx-whisper")
    return p

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p]).strip())

def dw(s):                       # 顯示寬度：中日韓算 1、英數算 0.5
    return sum(0.5 if ord(c) <= 0xff else 1 for c in s)

def cap_split(s, maxw):          # 超寬就切，但不切在英數中間
    parts, cur, curw, i = [], "", 0, 0
    while i < len(s):
        seg = s[i]
        if seg.isascii() and seg.isalnum():
            while i + 1 < len(s) and s[i+1].isascii() and s[i+1].isalnum():
                i += 1; seg += s[i]
        w = dw(seg)
        if curw + w > maxw and cur:
            parts.append(cur); cur, curw = "", 0
        cur += seg; curw += w; i += 1
    if cur:
        parts.append(cur)
    return parts

def chunks(text):                # 依標點斷句 → 太短的合併 → 過寬的再切
    toks, cur = [], ""
    for ch in text:
        if ch in "。！？":
            if cur.strip(): toks.append([cur.strip(), True])
            cur = ""
        elif ch in "，；、：—–…\n,;:":
            if cur.strip(): toks.append([cur.strip(), False])
            cur = ""
        elif ch in "「」『』（）()《》":
            continue
        else:
            cur += ch
    if cur.strip(): toks.append([cur.strip(), False])
    out = []
    for t, strong in toks:
        if out and not out[-1][1] and (len(t) < 6 or len(out[-1][0]) < 8) and dw(out[-1][0]) + dw(t) <= MAXW:
            out[-1][0] += t; out[-1][1] = strong
        else:
            out.append([t, strong])
    capped = []
    for t, _ in out:
        capped += cap_split(t, MAXW)
    return [c for c in capped if c.strip()]

def fmt(t):
    ms = round((t - int(t)) * 1000); sec = int(t)
    if ms >= 1000: ms -= 1000; sec += 1
    return f"{sec//3600:02d}:{sec%3600//60:02d}:{sec%60:02d},{ms:03d}"

def font_name():
    for f in glob.glob(os.path.expanduser("~/Library/Fonts/*")):
        if "openhuninn" in os.path.basename(f).lower():
            return "jf-openhuninn-2.1"
    print("  （沒裝 jf 粉圓，字幕改用 PingFang TC）")
    return "PingFang TC"

def font_size(max_width, portrait):
    """直式字級 ＝ 由「最長那一行的字數」反推，不是固定值。
    校準基準：jf 粉圓在 1080 寬、16 個全形字用 FontSize 11 剛好塞滿，
    所以「字級 × 字數 ≈ 176」是滿版線；取 165 留約 6% 安全邊界。"""
    if not portrait:
        return 30
    return max(10, min(18, int(165 / max(1.0, max_width))))

# ---------- 主流程 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    ap.add_argument("--landscape", action="store_true")
    ap.add_argument("--no-burn", action="store_true")
    ap.add_argument("--out-suffix", default="", help="讀 projects/<代號><後綴>/，配合 assemble.py 的同名參數")
    a = ap.parse_args()
    portrait = not a.landscape

    src = os.path.join(ROOT, "assets", a.code)
    proj = os.path.join(ROOT, "projects", a.code + a.out_suffix)
    tmp = os.path.join(proj, "temp")
    narr = json.load(open(os.path.join(src, "narration.json"), encoding="utf-8"))
    clips = sorted(glob.glob(os.path.join(tmp, "clip_*.mp4")))
    if len(clips) != len(narr):
        sys.exit(f"旁白稿 {len(narr)} 段、但影片有 {len(clips)} 頁——段數一定要一致，"
                 f"否則第 2 頁之後全部音畫錯位。先修 narration.json 或素材再重跑 assemble.py")

    try:
        from opencc import OpenCC
        cc = OpenCC("s2twp").convert
    except ImportError:
        print("  （沒裝 OpenCC，跳過簡轉繁比對；建議 pip3 install --user OpenCC）")
        cc = lambda s: s

    def norm(s):
        return re.sub(r"[\s，。！？、；：「」『』（）()vs\.·\-]", "", cc(s).lower())

    srt, idx, offset = "", 1, 0.0
    print(f"辨識 {len(narr)} 段（第一次會下載 whisper 模型，之後離線）：")
    for i, clip in enumerate(clips, 1):
        nn = f"{i:02d}"
        audio = os.path.join(src, "audio", f"slide_{nn}.ready.mp3")
        if not os.path.exists(audio):
            sys.exit(f"缺 {audio}，先跑 prep_audio.py")
        cache = os.path.join(tmp, f"words_{nn}.json")
        if os.path.exists(cache):
            words = json.load(open(cache, encoding="utf-8"))
        else:
            subprocess.run([mlx_bin(), audio, "--model", MODEL, "--language", "zh",
                            "--word-timestamps", "True", "--output-format", "json",
                            "--output-name", f"asr_{nn}", "--output-dir", tmp],
                           check=True, capture_output=True)
            j = json.load(open(os.path.join(tmp, f"asr_{nn}.json"), encoding="utf-8"))
            words = [{"word": w.get("word", ""), "start": w.get("start"), "end": w.get("end")}
                     for seg in j.get("segments", []) for w in seg.get("words", [])]
            json.dump(words, open(cache, "w", encoding="utf-8"), ensure_ascii=False)

        heard = "".join(w["word"] for w in words)
        A, B = Counter(norm(narr[i-1])), Counter(norm(heard))
        sim = sum((A & B).values()) / max(1, sum(A.values()))
        flag = "✓" if sim >= THRESH else "檢查"
        print(f"  [{nn}] {flag} 相似度 {sim:.2f}  你唸的：{cc(heard)[:20]}…")

        cd = dur(clip)
        speech_start = max(0.0, words[0]["start"] - 0.05) if words else 0.0
        speech_end = min(cd, words[-1]["end"]) if words else cd
        span = max(0.5, speech_end - speech_start)
        flat = []
        for w in words:
            t = re.sub(r"\s+", "", w["word"] or "")
            n = len(t) or 1
            for j2 in range(len(t)):
                flat.append(w["start"] + (w["end"] - w["start"]) * (j2 / n))
        ch = chunks(narr[i-1])
        total = sum(len(re.sub(r"\s+", "", c)) for c in ch) or 1

        def time_at(k):
            if not flat:
                return speech_start + (k / total) * span
            k2 = min(len(flat)-1, max(0, round(k * len(flat) / total)))
            return min(max(flat[k2], speech_start), speech_end)

        cum = 0
        for k, c in enumerate(ch):
            n = len(re.sub(r"\s+", "", c))
            st = offset + time_at(cum); cum += n
            en = offset + (speech_end if k == len(ch)-1 else time_at(cum))
            if en - st < 0.6:
                en = st + 0.6
            srt += f"{idx}\n{fmt(st)} --> {fmt(en)}\n{c}\n\n"
            idx += 1
        offset += cd

    srt_path = os.path.join(proj, "subtitles.srt")
    open(srt_path, "w", encoding="utf-8").write("﻿" + srt)
    maxw = max(dw(l) for l in srt.splitlines() if l and "-->" not in l and not l.isdigit())
    fs = font_size(maxw, portrait)
    mv = 115 if portrait else 30
    print(f"\n→ {srt_path}（最長一行 {maxw:.0f} 全形字寬 → FontSize={fs}、MarginV={mv}）")

    if a.no_burn:
        return
    style = (f"FontName={font_name()},FontSize={fs},MarginV={mv},"
             f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=0,Alignment=2")
    out = os.path.join(proj, "final.mp4")
    subprocess.run(["ffmpeg", "-y", "-i", "video.mp4",
                    "-vf", f"subtitles=subtitles.srt:force_style='{style}'",
                    "-c:a", "copy", "-c:v", "libx264", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "final.mp4"],
                   cwd=proj, check=True, capture_output=True)
    print(f"→ {out}  ← 這就是成品（{dur(out):.1f} 秒）")

if __name__ == "__main__":
    main()
