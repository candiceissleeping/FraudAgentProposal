# 論文計畫書（第一至四章）

12/23 交系辦。格式參考學長論文（臺大資管所碩士論文）。

- `src/ch1.md`、`src/ch2.md`：內文，引用寫成 `[@key]`，建置時依出現順序編號
- `src/refs_meta.json`：Crossref / arXiv 查到的書目資料（2026-12-13）；`src/refs_extra.json`：PCAOB 準則、SEC 新聞稿等
- `build.py`：產生 .docx（標楷體 + Times New Roman，12 pt，1.5 倍行高）
- `fig_architecture.py`：畫圖 3.1（需 matplotlib、Noto Sans CJK）
- `lo_update.py`：用 LibreOffice 更新目次並輸出 .docx 與 .pdf
- `out/`：成品

建置：
```
python3 proposal/build.py /tmp/raw.docx
python3 proposal/lo_update.py /tmp/raw.docx proposal/out/thesis_proposal.docx proposal/out/thesis_proposal.pdf
```
