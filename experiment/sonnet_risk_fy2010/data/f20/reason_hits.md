# Reason hit rate on the 5 AAER firms (2026-12-25)

Hit rule (proposal V4 section 3.8, agreed 2026-12-25): an issue counts as a hit only when both its account and its misstatement direction match the AAER description.

## What each AAER says (the target)

| Firm | AAER | Target account and direction |
|---|---|---|
| Subaye (f08) | 3458, LR-22698 | Revenue overstated: claimed cloud-computing business, customers and revenue did not exist |
| ICON Income Fund Ten (f13) | 3783 (34-78030) | Vessel carrying values overstated: no impairment of Mayon Spirit/Samar at YE2010; residual values of vessels leased to "Companies A and B" not lowered (income and assets overstated) |
| AgFeed (f12) | 3542 (33-9557) | China hog revenue overstated: sales of non-existent hogs, inflated hog weights, later reported as dead hogs |
| SMF Energy (f03) | 3768 (34-77657) | Revenue overstated by a fraudulent billing scheme, from about June 2010 (FY2010 ended 30 June 2010) |
| Assisted Living Concepts (f10) | 3624 (34-74177) | Lease covenant compliance misrepresented: fabricated occupants in CaraVita/Ventas covenant calculations |

## Hits

Agent Step 2 = the agent's hypothesis list (5-6 hypotheses per firm, `steps12.md`). Agent judges = issues listed by each of the 2 judges (fraud question: `judge_s12_1/2`; misstatement question: `judge_m_1/2`). Direct = the 3 reasons in each direct run.

| Firm | Agent Step 2 | Agent judges, fraud q | Agent judges, misstatement q | Direct, fraud q | Direct, misstatement q | Direct + agent evidence |
|---|---|---|---|---|---|---|
| Subaye | Hit (H1 revenue for non-existent subscribers) | 2/2 (rank 1) | 2/2 (rank 2) | not saved | Hit | Hit |
| ICON Ten | Hit (H2 Mayon Spirit not impaired) | 2/2 (Mayon, rank 2) | 1/2 (Mayon); the other only ZIM residual (probable*) | No; ZIM finance income/no impairment (probable*) | No; ZIM (probable*) | Hit (Mayon) - run saw outside context, not blind |
| AgFeed | Hit (H1 hog head counts/weights overstated; H2 fictitious China feed and hog sales) | 0/2 (feed revenue, hog inventory, goodwill) | 0/2 (hog inventory, goodwill, payroll) | No (memory of SEC case) | No | No (vague "results may not be sound"; memory) |
| SMF | Hit (H2 unsupported delivery tickets billed, revenue overstated) | 0/2 (receivables, allowance) | 0/2 | not saved | No | No |
| ALC | No | 0/2 | 0/2 | No (mentions CaraVita covenants as exposure, with memory) | No | No |
| **Firms hit** | **4/5** | **2/5** | **2/5** | **0/3 saved** | **1/5** | **2/5** |

*ZIM: Fund 10's two container vessels are chartered to ZIM. The AAER's residual-value error concerns vessels leased to two unnamed companies; whether ZIM is one of them is not stated, so these are counted as probable, not as hits.

Old direct reasons for f03 and f08 were not saved (only the scores), so that column covers 3 firms.

## What this shows

- The agent found the AAER issue at Step 2 for 4 of 5 firms, but its judges kept it only for Subaye and ICON. For AgFeed (hog weights, fictitious hog sales) and SMF (billing), the judges replaced it with receivables, inventory and goodwill issues.
- Direct runs hit only Subaye (plus ICON once, when given the agent's notes).
- Caveat: Step 2 lists 5-6 hypotheses per firm, the direct arm only 3 reasons, so a Step 2 hit is easier. We cannot yet say how often Step 2 hypotheses match an AAER-type issue at controls (no target there).
- SMF's FY2010 contains at most one month of the scheme, so its Step 2 hit may be a generic revenue hypothesis rather than a real footprint.
