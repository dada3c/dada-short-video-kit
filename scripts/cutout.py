#!/usr/bin/env python3
"""主角去背：把一般圖片變成「帶 alpha 的透明 PNG」，本機跑、不上雲、不用 API key。

用法：
  python3 scripts/cutout.py assets/<專案代號>          # 批次：把該資料夾所有 NN_fg.* 去背
  python3 scripts/cutout.py 某張圖.png                  # 單張，輸出同名 _cut.png
  python3 scripts/cutout.py 某張圖.png -o 輸出.png

第一次跑會自動下載 u2net 模型（約 170MB）到 ~/.u2net/，之後完全離線。

為什麼一定要去背：分層影片的「主角」必須跟背景分開，才能各自動起來做出視差
（背景慢慢推近、主角輕輕呼吸浮動）。整張圖一起放大只是投影片，不是影片。
"""
import os, sys, glob, argparse

def load_rembg():
    try:
        from rembg import remove, new_session
    except ImportError:
        sys.exit("缺 rembg：pip3 install --user rembg\n（注意：rembg 的命令列工具在某些機器會壞，本腳本只用它的 Python API）")
    return remove, new_session

def cut_one(remove, session, src, dst):
    from PIL import Image
    img = Image.open(src).convert("RGBA")
    out = remove(img, session=session)
    out.save(dst)
    # 驗收：alpha 不能整片不透明（＝根本沒去到）也不能整片透明（＝主角被吃掉）
    alpha = out.split()[-1]
    lo, hi = alpha.getextrema()
    px = out.size[0] * out.size[1]
    kept = sum(alpha.histogram()[200:]) / px
    status = "OK"
    if hi == 0 or kept < 0.02:
        status = "⚠️ 幾乎全透明——主角可能被整個吃掉，換一張主體更明確的圖"
    elif lo > 200:
        status = "⚠️ 幾乎沒去到背景——這張圖主體跟背景可能分不開"
    print(f"  {os.path.basename(src)} → {os.path.basename(dst)}  保留 {kept*100:.0f}%  {status}")
    return status == "OK"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="資料夾或單張圖")
    ap.add_argument("-o", "--out", help="單張模式的輸出檔名")
    a = ap.parse_args()
    remove, new_session = load_rembg()
    session = new_session("u2net")

    if os.path.isdir(a.target):
        srcs = []
        for pat in ("[0-9][0-9]_fg.png", "[0-9][0-9]_fg.jpg", "[0-9][0-9]_fg.jpeg", "[0-9][0-9]_fg.webp"):
            srcs += glob.glob(os.path.join(a.target, pat))
        srcs = sorted(srcs)
        if not srcs:
            sys.exit(f"{a.target} 裡找不到 NN_fg.png 這種主角圖（例：01_fg.png）")
        print(f"去背 {len(srcs)} 張：")
        ok = sum(cut_one(remove, session, s, os.path.splitext(s)[0] + "_cut.png") for s in srcs)
        print(f"\n完成 {ok}/{len(srcs)} 張乾淨去背。有 ⚠️ 的請換圖重生再跑一次。")
    else:
        dst = a.out or os.path.splitext(a.target)[0] + "_cut.png"
        cut_one(remove, session, a.target, dst)

if __name__ == "__main__":
    main()
