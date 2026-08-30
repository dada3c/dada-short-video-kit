# 範例素材包 — 沒空自己準備素材？先用這包跑通

這是一支現成的六頁短影音素材：六張背景、六張主角、旁白稿、六段旁白錄音。
目的是讓你**先把整條產線跑通一次**，知道每一步長什麼樣，之後再換成自己的東西。

```bash
python3 scripts/gate.py       範例 plan
python3 scripts/cutout.py     assets/範例
python3 scripts/prep_audio.py 範例
python3 scripts/assemble.py   範例
python3 scripts/subtitles.py  範例
python3 scripts/cover.py      範例 --hook "別再放投影片"
python3 scripts/frame_check.py 範例
python3 scripts/gate.py       範例 render
```

跑完在 `projects/範例/final_with_cover.mp4`。

## 關於這包的旁白

錄音是用 macOS 內建語音（`say -v Meijia`）產生的，不是真人。
**這是刻意的** —— 讓你不用先錄音就能跑通全部步驟，也順便示範「來不及錄音時的頂替方案」。

換成你自己的聲音，就是把 `audio/slide_01.aiff` 換成你錄的檔（m4a／mp3／wav 都吃），
然後重跑 `prep_audio.py` 之後的步驟。**真人聲音永遠比合成的好聽**，正式作品請自己錄。

## 關於這包的圖

背景與主角都是 AI 生的（gpt-image-2），比例 9:16。
六張主角是**以第一張為基準改動作**產生的，所以臉、眼鏡、衣服都一致 ——
這就是 `assets/README.md` 講的「保持角色一致的訣竅」，你可以直接看成品確認效果。

## 換成你自己的東西

把整個 `範例/` 複製一份改名，然後：
1. 換掉六組 `NN_bg` 與 `NN_fg`
2. 改 `narration.json`（段數要跟圖片組數一樣）
3. 換掉 `audio/` 裡的錄音
4. 從 `gate.py plan` 重新跑一次
