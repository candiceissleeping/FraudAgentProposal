# Why the agent missed 4 of 5 fraud firms (20-firm run, 2026-12-24)

Sources: SEC orders for each AAER (sec.gov PDFs below), agent outputs in data/audit_v5/fNN/runs/r50/tables (step1, step2, judge_s12_1/2; not in git).

| Firm (agent P, rank) | What the SEC case says | Did the agent see it? | Type |
|---|---|---|---|
| ICON Income Fund Ten (0.035, 18/20) | AAER-3783 (34-78030): Icon did not impair the Mayon/Samar vessels at YE2010 (about $18M each needed) and kept residual values too high; Fund 10 net income overstated at YE2010. Accounting errors under 13(a)/13(b)(2), not fraud charges. | Yes. Both judges list "Mayon Spirit carried at 31.4M may be worth less than book" and ZIM residuals, then call it "estimation risk, not intentional misstatement". | Found, then discounted |
| AgFeed (0.08, 7-8/20) | AAER-3542 (33-9557): Chinese management booked sales of non-existent hogs and inflated hog weights (about $239M over 2008-2011), later reported the fake hogs as dead. | Partly. Judges flag China feed revenue/receivables and hog inventory, but treat the big 2010 loss and impairments as "not a flattering result". No step looked at hog deaths/mortality. | Nearby, then discounted |
| Assisted Living Concepts (0.05, 12-14/20) | AAER-3624 (34-74177): CEO/CFO put fabricated occupants (employees, relatives) into the CaraVita/Ventas lease covenant calculations to hide covenant breaches. | No. The 10-K only says "in compliance with all master lease covenants"; no step tested occupancy covenants. Text quality also hurt: the build mask for ticker "ARE" replaced every word "are" with "AC18" (362 times) in this firm's 10-K. | No numeric footprint in the filing |
| SMF Energy (0.05, 12-14/20) | AAER-3768 (34-77657): fraudulent billing scheme from about June 2010 to March 2012. | No. FY2010 ended 30 June 2010, so at most one month of the scheme is in the scored year. | Out of window |

Why controls scored above the fraud firm in their own group:
- AgFeed group: the 3 controls are small Chinese reverse-merger agriculture firms (Biqi 0.315, Asia Green 0.285, Anhui Taiyang 0.26) with unverifiable cash sales, receivables jumps and land purchases. These are general red flags; AgFeed's real scheme left fewer such traces in FY2010.
- SMF and ALC groups: controls had ordinary anomalies (RTS Oil revenue before production 0.11; LifeCare covenant failure 0.095), the fraud firms had none in the scored year.
- ICON group: ICON (0.035) was above 2 of 3 ATEL funds; the issue was found but scored low.

Takeaways:
1. 2 of 4 misses (SMF, ALC) have little or no footprint in the FY2010 10-K/10-Q: no reading method would catch them from these documents.
2. 2 of 4 (ICON, AgFeed) are judge problems: the right area was found and then dismissed. The judge prompt asks about intentional misstatement, but ICON's AAER is for material errors without fraud charges, and AAER labels include such cases.
3. Data bug: build.py ticker masks can hit common words (f10 "ARE" -> every "are"; f14 "LLC" -> AC161). Fix before more runs.
