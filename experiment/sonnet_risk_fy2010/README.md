# Sonnet 直接給風險分數（FY2010，一次一家）

目的：Sonnet 讀一家公司 FY2010 的 10-K，直接給 0-1 的財報舞弊風險分數。目標 100 家；目前已抽 50 家。

## 抽樣（program only，無模型呼叫）
- 母體：EDGAR full-index 2011 Q1-Q4 所有 10-K 申報者（8,619 個 CIK），種子 20261222 洗牌後依序取。
- 排除：SIC 6189（資產證券化信託）、6221（商品基金）、6770（空殼公司）、無 SIC；以及沒有原始 FY2010 10-K 者。
- FY2010 定義：Compustat 慣例（會計年度結束於 2010/06–2011/05），與 Bao et al. 2020 的 YEARA 相同。
- 抽到第 56 名時湊滿 50 家；略過的 6 家在 data/sample50_skipped.csv。
- 公司名稱是 EDGAR 現在的名稱，不一定是 2010 年的名稱。

## 10-K 文字
- 原始 10-K 主文件轉純文字；財報放在 EX-13（年報附件）的 3 家（ManpowerGroup、Teche、Bryn Mawr）已把 EX-13 接在後面。
- 文字檔在專案資料夾 experiments/sonnet_risk_fy2010/10k/（不進 git，約 17 MB）。尚未匿名化。

## 標籤
- aaer_fy2010_bao = 1：CIK 在 Bao et al. (2020) AAER_firm_year.csv 且 YEARA = 2010。50 家中 1 家（Orrstown Financial Services, CIK 826154）。
- Bao 清單有收錄截止日（清單中最晚的舞弊年度是 2015）；之後才發布、涉及 FY2010 的 AAER 要另外對照 SEC 網站。
- data/fraud2010.csv：Bao 清單中 FY2010 被標舞弊且有 FY2010 10-K 的 31 家（備用，若要另加一組已知舞弊公司）。
