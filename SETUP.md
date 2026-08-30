# SETUP — 給第一次拿到這包的你

跟著這份跑一次，你的電腦就能重現整條「圖 → 影片」產線。
**先在家跑完第 1、2 節再進教室**（要下載約 1.8GB 的模型，一整間教室同時下載會塞死網路）。

---

## 0. 這包在做什麼

你提供三樣東西：**背景圖、主角圖、自己唸的旁白**。
它幫你做完剩下六件事：

| 步驟 | 腳本 | 做什麼 |
|---|---|---|
| ① 去背 | `cutout.py` | 把主角從背景挖出來，變成透明 PNG |
| ② 整音 | `prep_audio.py` | 錄音統一成 48kHz、音量正規化、尾端補一口氣 |
| ③ 組裝 | `assemble.py` | 背景慢慢推近、主角呼吸浮動 → 視差動態 |
| ④ 字幕 | `subtitles.py` | 本機語音辨識抓時間戳、字幕文字用你的原稿 |
| ⑤ 封面 | `cover.py` | 片頭 0.6 秒大字卡（社群縮圖吃的就是第一幀）|
| ⑥ 複核 | `frame_check.py` | 出第一幀＋每頁對照表，讓人真的看過 |
| 隨時 | `gate.py` | 機械閘門：把「做完才發現」的錯擋在花時間之前 |

**不需要任何 API key，全部在你的電腦上跑，素材不上雲。**

---

## 1. 系統前置

需要兩樣東西：

1. **一台 Apple Silicon 的 Mac**（M 系列晶片）—— 語音辨識用的 mlx-whisper 只跑得動這個
2. **一個能讀資料夾、能執行指令的 AI 助理**（Claude Code、Codex CLI、ChatGPT App 之類）
   —— 整條產線是它幫你跑的，你不用自己打指令

```bash
# ① ffmpeg（影音處理，全部步驟都靠它）
brew install ffmpeg

# ② Python 套件（macOS 內建的 python3 就可以，3.9 以上）
pip3 install --user rembg mlx-whisper OpenCC pillow
```

字幕字型（**可選**）：搜尋「jf open 粉圓」下載 justfont 的免費開源字型，
用字體簿安裝（或直接丟進 `~/Library/Fonts/`）。沒裝的話會自動改用系統內建的 PingFang TC，一樣能跑。

---

## 2. 環境驗證 ＋ 預先下載模型（**一定要在家跑**）

```bash
python3 scripts/doctor.py --warmup
```

看到「全部就緒，可以進教室 🎬」才算過。它會順便把兩個模型抓下來：

| 模型 | 大小 | 用途 |
|---|---|---|
| u2net | 約 340MB | 去背 |
| whisper-large-v3-turbo | 約 1.5GB | 語音辨識抓詞時間戳 |

下載完就永久離線可用，之後開飛航模式都能跑。

---

## 3. 你要準備的東西（每個人都不一樣的部分）

| 項目 | 放哪 | 說明 |
|---|---|---|
| **背景圖** | `assets/<專案代號>/01_bg.png` | 你自己用 Gemini／ChatGPT／任何生圖工具產的，**不要放主角** |
| **主角圖** | `assets/<專案代號>/01_fg.png` | 單一主體、背景越乾淨越好（去背才乾淨）|
| **旁白稿** | `assets/<專案代號>/narration.json` | 一段一句的陣列，**段數必須等於背景圖張數** |
| **你的錄音** | `assets/<專案代號>/audio/slide_01.m4a` | 手機語音備忘錄、QuickTime 都行，一段一個檔 |
| **封面鉤子** | 跑 `cover.py` 時用 `--hook` 給 | ≤8 個全形字 |

完整的素材規格與可直接複製的生圖提示詞 → [`assets/README.md`](./assets/README.md)

> **完全不想準備素材、只想先看它怎麼跑？** 包裡附了現成的 `assets/範例/`，
> 把下面第 5 節的指令裡「我的第一支」換成「範例」就可以直接跑。
>
> 沒空錄音想先跑通？Mac 內建語音先頂著：
> `say -v Meijia "第一段旁白" -o assets/<專案代號>/audio/slide_01.aiff`

---

## 4. 你可以調的參數

| 想改什麼 | 怎麼改 | 預設 |
|---|---|---|
| 背景推近的幅度 | `assemble.py --bg-zoom 0.12` | 0.06（整段推近 6%）|
| 主角呼吸幅度 | `assemble.py --fg-breath 0.05` | 0.02（±2%）|
| 主角上下浮動 | `assemble.py --fg-float 30` | 10 像素 |
| 同素材做對照版 | `assemble.py --out-suffix _強調版`（`subtitles.py` 帶同一個參數）| 無 |
| 主角佔畫面寬度 | 改 `scripts/assemble.py` 裡的 `0.78` | 直式 78%、橫式 42% |
| 頁間淡入淡出 | 改 `scripts/assemble.py` 的 `FADE` | 0.4 秒 |

> 動態幅度預設值是「發到社群剛好、不暈」的設定。
> 要投影給一整間教室看、後排也要看得出差別，可以臨時拉大：
> `--bg-zoom 0.12 --fg-breath 0.05 --fg-float 30`
| 字幕一行最多幾字 | `scripts/subtitles.py` 的 `MAXW` | 16 個全形字 |
| 字幕高度 | `scripts/subtitles.py` 的 `mv` | 直式 115（約畫面 60% 高）|
| 封面停留秒數 | `cover.py --hold` | 0.6 秒 |

⚠️ **字幕高度不要自己往下調**：FB／IG Reels 底部約 20% 會被平台自己的 UI
（帳號名、文案、按讚留言鈕）蓋住，字幕壓太低觀眾根本看不到。

---

## 4.5 你唯一要自己維護的檔：`我的偏好.md`

那是你的長期記憶。把「每次都成立」的要求寫進去（尺寸、片長、字幕大小、語氣、常踩的坑），
AI 每次開工前會先讀它。

不用自己編輯，跟 AI 說「**把這個要求寫進我的偏好**」就好。

> 判斷線：這件事下次還會發生嗎？會 → 寫進偏好；只是這支片的狀況 → 講一次就好。

## 5. 第一次跑（照順序）

**正常的做法是跟你的 AI 說一句話：**

```
處理 assets/我的第一支 這個專案，直式，做到出封面跟複核圖
```

成品會出現在 `projects/我的第一支/final_with_cover.mp4`。

它會邊做邊回報，你要看的是這三個數字：

- **去背保留幾 %** —— 太低代表主角被吃掉了，換圖
- **辨識相似度** —— 0.85 以上就好；同音字（它／他）不用管
- **兩道閘門過了沒** —— 沒過它會告訴你卡在哪一條

<details>
<summary>想知道它到底在跑什麼（備援用，正常不需要）</summary>

```bash
python3 scripts/gate.py       我的第一支 plan     # 先擋錯，零成本
python3 scripts/cutout.py     assets/我的第一支
python3 scripts/prep_audio.py 我的第一支
python3 scripts/assemble.py   我的第一支
python3 scripts/subtitles.py  我的第一支
python3 scripts/cover.py      我的第一支 --hook "別再放投影片"
python3 scripts/frame_check.py 我的第一支
python3 scripts/gate.py       我的第一支 render   # 交片前再擋一次
```

</details>

---

## 6. FAQ（都是真的踩過的）

**Q：去背完主角不見了 / 整片透明？**
A：那張圖的主體跟背景分不開（例如主角本來就是半透明、或畫面太複雜）。
換一張「單一主體、背景乾淨」的圖重生。`cutout.py` 會直接告訴你保留了幾 %。

**Q：字幕燒出來變成一排空格？**
A：字型找不到。libass 找不到字型不會報錯，會直接畫空白。
裝 jf 粉圓，或讓它 fallback 到 PingFang TC。

**Q：字幕跟聲音對不上、越後面差越多？**
A：九成是「改過音檔但沒重跑 `assemble.py`」。字幕的時間位移是用**實際的 clip 長度**累加的，
音檔換了 clip 沒換，從第二頁開始就一路歪。順序永遠是：先組裝、再上字幕。

**Q：為什麼字幕文字跟我唸的不完全一樣？**
A：**這是刻意的。** 字幕文字一律用 `narration.json` 的原稿，語音辨識只負責提供時間。
辨識一定會聽錯字（尤其專有名詞），拿它當字幕文字等於把錯字燒死在影片上。

**Q：影片看起來還是很像投影片？**
A：檢查 `01_fg_cut.png` 是不是真的有透明背景（用預覽程式打開看有沒有格子底）。
沒有去背成功的話，主角就跟背景黏在一起、只會整張一起放大。

**Q：Threads 發不出去、一直 UNKNOWN ERROR？**
A：Threads 對編碼很挑，而且影片上限 60 秒。發之前先重轉碼一次：
```bash
ffmpeg -y -i final_with_cover.mp4 -c:v libx264 -profile:v high -level 4.0 \
  -pix_fmt yuv420p -r 30 -c:a aac -b:a 128k -ar 44100 -movflags +faststart out_th.mp4
```

**Q：我是 Intel Mac / Windows？**
A：這包的語音辨識（mlx-whisper）只支援 Apple Silicon。其他步驟都能跑，
字幕那步要改接雲端語音辨識服務——不在本課範圍。
