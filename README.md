# 分層短影音 Kit — 讓 AI 幫你把圖變成會呼吸的影片

> 你自己生圖、自己錄一段旁白，剩下的交給 agent：去背、分層動態、對齊字幕、封面、品質檢查，
> 一句話跑完，產出可以直接發 IG Reels／FB Reels／Threads 的直式短影音。
>
> **全程在你自己的電腦跑，不需要任何 API key、不用付費、素材不上雲。**

---

## 第一次拿到這包？

先看 **[`SETUP.md`](./SETUP.md)** — 安裝、環境驗證、要改成你自己的東西、FAQ 全在那。

## 流程長這樣

```
你用自己習慣的生圖工具（Gemini / ChatGPT / 任何一家）產圖
   ↓  丟進 assets/<你的專案代號>/
   01_bg.png  01_fg.png       ← 背景一張、主角一張（每頁都要）
   narration.json             ← 旁白稿，一段一句
   audio/slide_01.m4a         ← 你自己唸的旁白（手機錄就行）
   ↓
   ① cutout      去背       主角挖出來變透明 PNG
   ② prep_audio  整音       48kHz、音量正規化、補尾音
   ③ assemble    組裝       背景推近 ＋ 主角呼吸浮動 ＝ 視差
   ④ subtitles   字幕       本機辨識抓時間、用你的原稿當文字
   ⑤ cover       封面       片頭 0.6 秒大字卡（社群縮圖就吃這一幀）
   ⑥ frame_check 複核       第一幀＋每頁對照表，人真的看過
   ↓
projects/<你的專案代號>/final_with_cover.mp4   ← 拿去發
```

## 對 AI Agent 的入口

| 你用的 AI | 讀哪一份 |
|---|---|
| Claude Code | [`CLAUDE.md`](./CLAUDE.md) |
| Codex / ChatGPT App / Gemini CLI / 其他 | [`AGENTS.md`](./AGENTS.md) |
| 接續上次沒做完的 | [`HANDOFF.md`](./HANDOFF.md) |

跟 agent 說這一句就好：

```
處理 assets/我的第一支 這個專案，直式，做到出封面跟複核圖
```

## 對人的快速操作

```bash
python3 scripts/gate.py     我的第一支 plan      # 先檢查，別做白工
python3 scripts/cutout.py   assets/我的第一支
python3 scripts/prep_audio.py 我的第一支
python3 scripts/assemble.py 我的第一支
python3 scripts/subtitles.py 我的第一支
python3 scripts/cover.py    我的第一支 --hook "八個字的鉤子"
python3 scripts/frame_check.py 我的第一支
python3 scripts/gate.py     我的第一支 render    # 交片前再檢查一次
```

## 這包的三個設計重點（也是課堂重點）

1. **分層才叫影片**：背景跟主角要拆開、各自用不同速度動，畫面才有深度。
   整張圖一起放大縮小，那叫投影片。
2. **字幕的時間跟文字要分開來源**：時間用語音辨識的詞時間戳，文字用你的原稿。
   拿辨識結果當字幕文字，等於把它聽錯的字永久燒在影片上。
3. **會重做的錯誤要擋在花時間之前**：`gate.py` 就是那道閘門。
   剪片不要靠記憶，靠檢查表。

## 素材規格

看 [`assets/README.md`](./assets/README.md)（含可以直接複製的生圖提示詞範本）。

## 想先跑跑看？

包裡附了兩個現成的專案，不用準備任何素材：

- [`assets/範例/`](./assets/範例/README.md) — 完整的六頁素材，直接跑就有成品
- [`assets/範例_故意做壞/`](./assets/範例_故意做壞/README.md) — 故意做壞的專案，跑 `gate.py plan` 看它擋下什麼
