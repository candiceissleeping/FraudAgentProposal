# Small test: predicting SEC staff comments on Form 10-K

Five first-round comment letters (2025 or later, 10-K only, 2 to 5 comments, non-financial), chosen with a fixed random seed.
LLM: one call with the whole 10-K and the earnings press release. AGENT: read/search tools over the same documents plus earlier comment letters sent to other companies. Each predicts at most 10 comments; a model judge matches them to the comments actually issued. One run per method; the judge's decisions have not been checked by a person.

| Company | Letter date | Actual comments | 10-K words | LLM specific | AGENT specific | LLM specific or partial | AGENT specific or partial | Agent tool calls | Precedent letters available |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| COSTCO WHOLESALE CORP /NEW (COST) | 2025-03-19 | 5 | 34,598 | 2 | 2 | 5 | 3 | 16 | 464 |
| COPART INC (CPRT) | 2026-04-14 | 2 | 50,229 | 2 | 2 | 2 | 2 | 13 | 561 |
| ECOLAB INC. (ECL) | 2025-04-07 | 5 | 98,803 | 1 | 0 | 1 | 1 | 26 | 495 |
| MOHAWK INDUSTRIES INC (MHK) | 2025-12-19 | 4 | 47,793 | 4 | 3 | 4 | 3 | 20 | 495 |
| PayPal Holdings, Inc. (PYPL) | 2025-05-05 | 2 | 74,941 | 0 | 1 | 1 | 1 | 21 | 492 |
| **Total** | | 18 | | 9 | 8 | 13 | 10 | | |
