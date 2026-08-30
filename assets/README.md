# 素材規格 — 你要餵給產線的東西

一個專案一個資料夾，長這樣：

```
assets/我的第一支/
├── 01_bg.png          ← 第 1 頁的背景（不要有主角）
├── 01_fg.png          ← 第 1 頁的主角（單一主體、背景乾淨）
├── 02_bg.png
├── 02_fg.png
├── …（幾頁就幾組，建議 5-6 頁）
├── narration.json     ← 旁白稿，段數必須等於背景圖張數
└── audio/
    ├── slide_01.m4a   ← 你自己唸的第 1 段
    └── slide_02.m4a
```

跑完 `cutout.py` 之後會多出 `01_fg_cut.png`（去背版），那才是組裝時真正用到的。

---

## 圖片規格

| 項目 | 規格 | 為什麼 |
|---|---|---|
| 比例 | **直式 9:16**（1024×1536 或更大都可以）| 產圖比例跟影片不一樣的話，組進去會被裁掉重點 |
| 背景圖 | **不要放主角**、畫面 55%–65% 高度不要放重要細節 | 那一帶會被字幕蓋住 |
| 主角圖 | **單一主體**、背景越單純越好（純色最理想）| 去背才乾淨；背景複雜會把主角邊緣咬掉 |
| 圖上的字 | **不要放中文字** | 生圖工具的中文常常糊掉或寫錯字；文字內容一律交給字幕 |
| 內容 | 不要有真實品牌 logo、不要畫真人肖像或特定卡通角色 | 對外發布會有肖像與商標問題 |

> 為什麼主角不要直接叫生圖工具「去背輸出透明 PNG」？
> 多數工具的透明輸出品質很不穩（邊緣有殘留、主體被咬掉）。
> **正常出圖 → 本機去背**才是穩的做法，而且去背是離線跑、不花錢。

---

## 可以直接複製的生圖提示詞

**背景（每頁一張，把「情境描述」換成你這一頁在講的事）**

```
premium original 3D animated-film still, {情境描述}, no characters in frame,
soft rounded environment design, warm cinematic lighting, volumetric light,
vibrant saturated colors, shallow depth of field, vertical 9:16 composition,
keep the lower-middle area visually simple, no text, no logos
```

**主角（整支片建議用同一個角色，才有連貫感）**

```
premium original 3D animated-film character render, {角色描述：例 a friendly
office worker in a light blue shirt}, {動作：例 pointing at something with a
surprised expression}, full body, plain solid light-gray background,
warm rim light, vertical composition, no text, no logos
```

**保持角色一致的訣竅**：第一張生好之後，後面每一張都用「以這張圖為基準、只換動作／表情」的方式改圖
（各家工具都有「以圖生圖／編輯這張」的功能），不要每次重新用文字生——
重新生的角色臉會一直變，整支片看起來像四個不同的人。

---

## 旁白稿 narration.json

```json
[
  "第一段。直式一頁停 5 到 9 秒，所以一段抓 25 到 60 個字剛剛好。",
  "第二段。句子之間多用逗號斷開，字幕才不會一行太長被切掉。",
  "第三段。結尾丟一個問題給觀眾，留言率會差很多。"
]
```

規則：
- **段數 ＝ 背景圖張數 ＝ 錄音段數**，三個對不上，第二頁之後全部音畫錯位
- 每段 25–60 字（`gate.py plan` 會提醒你）
- 一句話不要超過 16 個全形字沒有標點，否則字幕會被迫縮小或斷行
- 唸得出口最重要：數字寫成你會唸的樣子（4.5 寫「四點五」）、英文專有名詞少放

---

## 錄音

手機的語音備忘錄、Mac 的 QuickTime「新增音訊錄製」都可以。一段錄一個檔，存成
`audio/slide_01.m4a`、`slide_02.m4a`…（wav／mp3／aiff 也吃）。

錄的時候：找安靜的地方、嘴巴離麥克風一個拳頭、唸錯就整段重錄（比後製剪快）。
`prep_audio.py` 會幫你統一音量跟取樣率，不用自己調。
