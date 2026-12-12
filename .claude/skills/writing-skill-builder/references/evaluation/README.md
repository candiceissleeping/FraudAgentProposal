# 測試架構

用子代理比較兩份成品，例如有 skill 與沒有 skill、思考生成與直接生成、新版與舊版。為什麼這樣測、規模怎麼定，見 `../guide.md` 第五節；這裡只寫操作步驟。

## 要準備的東西

這些在建立流程的第 2 步準備，見 `../../SKILL.md`：
- `originals/`：留存篇，作者的原文，當答案。
- `briefs/`：給寫手的任務說明，包括題目、目標字數，以及打散成條列的材料。
- `thinking_key.md`：作者口述、經他確認的思考要點，每題一節。
- `tasks.json`：照 `tasks.example.json` 填。

## 一般的一輪

1. 執行 `python3 gen.py tasks.json`，產生所有 prompt。
2. **思考生成**（每題）。寫手與模擬者各是**同一個**子代理，從頭到尾用訊息接續，不要每一步都另開新的代理。
   1. 開一個寫手代理，讀 `writer_thinking_T*.txt`，做第一步，出題。
   2. 開一個模擬者代理，讀 `simulator_T*.txt`，回答選擇題。
   3. 把 `T*_answers.md` 的**內容**貼進給寫手的訊息，請它做第二步，畫地圖。寫手不讀其他檔案，所以要貼內容，不要給路徑。
   4. 傳訊息給同一個模擬者代理，請它讀 `sim_map_T*.txt`，審地圖。
   5. 把 `T*_map_reply.md` 的內容貼給寫手，請它做第三步，寫全文。
   - 不要把這五步併成一步，叫寫手一次交出選擇題、地圖與文章：這種寫法在 Sonnet 上可能被安全機制擋下（錯誤訊息含 `reasoning_extraction`）。萬一中途被擋，改回一問一答；仍然被擋，改用 Opus，或該題改測直接生成（見 `../guide.md` 第五節）。
3. **直接生成**（每題）：開一個寫手代理，讀 `writer_direct_T*.txt`。
4. **匿名**：`python3 blind.py <outdir> T1 <outdir>/T1.txt <outdir>/T1_direct.txt 思考生成 直接生成`。
5. **評審**：每題的評審各開一個代理，讀 `judge/prompt_T*_j*.txt`。

## 回歸測試（新版與舊版）

1. 整併或大改之前，先把現版複製到 skills 資料夾之外，當作舊版。
2. 寫兩份 tasks.json，`skilldir` 與 `outdir` 各自不同，例如 `runs/r3_old` 與 `runs/r3_new`。兩份都執行 `gen.py`。
3. 兩邊各開一個寫手代理，讀各自的 `writer_direct_T1.txt`。
4. 在新版的 outdir 匿名：`python3 blind.py runs/r3_new T1 runs/r3_new/T1_direct.txt runs/r3_old/T1_direct.txt 新版 舊版`。
5. 一位評審讀 `runs/r3_new/judge/prompt_T1_j1.txt`。tasks.json 可以把 `judges` 設為 1。

## 第一次驗證（有 skill 與沒有 skill）

照「回歸測試」的步驟做，舊版的 `skilldir` 改指向一個只放了空白 `SKILL.md` 的資料夾，名稱寫「無指引」。
