---
name: short-video-kit
description: 用「分層短影音 Kit」把使用者自備的背景圖、主角圖與旁白錄音，做成可以發 IG Reels／FB Reels／Threads 的直式短影音。當使用者說「處理 <專案代號>」「幫我把素材做成影片」「做一支直式短影音」而且工作目錄裡有這包 kit 時使用。全程本機執行、不需要 API key。不要用這個的情況：使用者要的是剪既有的實拍影片、或要從零生成動畫（那是別的工具的事）。
---

# 分層短影音 Kit 操作 Skill

完整規則在專案根目錄的 `CLAUDE.md`（其他 agent 讀 `AGENTS.md`）。這份是給你快速執行用的濃縮版。

## 執行順序

1. `python3 scripts/gate.py <代號> plan` — 沒過就停下來修，這步零成本
2. `python3 scripts/cutout.py assets/<代號>` — 去背，有 ⚠️ 的回報使用者換圖
3. `python3 scripts/prep_audio.py <代號>` — 錄音正規化
4. `python3 scripts/assemble.py <代號>` — 分層視差組裝（橫式加 `--landscape`）
5. `python3 scripts/subtitles.py <代號>` — 辨識時間戳 → SRT → 燒字幕
6. `python3 scripts/cover.py <代號> --hook "≤8字"` — 封面幀（社群縮圖靠這一幀）
7. `python3 scripts/frame_check.py <代號>` — 出複核圖，**要真的讀圖看過**
8. `python3 scripts/gate.py <代號> render` — 交片前最後一道

## 三條不可違反

- 字幕文字用原稿，辨識只給時間戳
- 先組裝、再上字幕（順序反了字幕必歪）
- 複核圖一定要真的打開看，不能只跑完就宣稱完成

## 常見停損點

段數不一致、去背把主角吃掉、字型沒裝導致字幕變空格、影片超過平台秒數上限——
這四件事都要回報使用者決定，不要自己改他的素材或旁白。
