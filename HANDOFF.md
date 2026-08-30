# HANDOFF — 交班檯

> **開工前**先讀最上面的「目前狀態」。**收工前**更新它。
> 寫的時候假設下一個接手的人（或 AI）完全沒看過你這段對話。

---

## 目前狀態

- **更新時間**：2026-08-31
- **最後操作者**：Claude Code（Opus 5）
- **進行中的專案**：無（包裡的兩個教學專案都已完成並驗證）
- **做到哪一步**：產線八支腳本全部實跑驗證過，含正向與負向測試
- **下一步（給拿到這包的你）**：
  1. `python3 scripts/doctor.py --warmup` 把環境跟模型準備好
  2. 想先看它怎麼跑 → `assets/範例/README.md`，照著跑一次
  3. 換自己的素材 → `assets/README.md` 有規格與生圖提示詞

---

## 紀錄

### 2026-08-31
- 操作者：Claude Code
- 完成：
  - 八支腳本（doctor／cutout／prep_audio／assemble／subtitles／cover／frame_check／gate）
  - `assets/範例/` 六頁完整素材包，端到端跑通（52.8 秒成品，兩道閘門都過）
  - `assets/範例_故意做壞/` 教具，`gate plan` 正確擋下段數不一致
  - `assemble.py` / `subtitles.py` 加 `--bg-zoom` `--fg-breath` `--fg-float` `--out-suffix`
- 修過的 bug：`prep_audio.py` 遇到同一段有多種格式（`.aiff` 與 `.m4a` 並存）時，
  兩個都會處理、後蓋前，結果取決於檔名排序 → 改成依副檔名優先序取一個並印提醒
- 已知取捨：預設的動態幅度是「發社群剛好、不暈」的設定，
  投影給整間教室看時差別偏細微，要拉大就用上面那三個參數

## 紀錄格式範例

```
## 日期
- 操作者：
- 專案：
- 完成：
- 待辦：
```
