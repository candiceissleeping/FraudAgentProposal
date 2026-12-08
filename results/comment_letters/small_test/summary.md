# Small test: predicting SEC staff comments on Form 10-K

5 first-round comment letters (2025 or later, 10-K only, 2 to 5 comments, non-financial), chosen with a fixed random seed; 16 actual comments in all. Each method predicts at most 10 comments; a model judge matches them to the comments actually issued. One run per method; the judge's decisions have not been checked by a person.

Methods:

- LLM: one call with the whole 10-K and the earnings press release
- AGENT: read/search tools over the same documents plus earlier comment letters to other companies
- NAME: one call with only the company's name, industry and 10-K filing date

## Actual comments predicted, per company

Specific match = same disclosure and same request. Each cell: specific / specific or partial.

| Company | Letter date | Actual comments | 10-K words | LLM | AGENT | NAME |
|---|---|---:|---:|---:|---:|---:|
| COSTCO WHOLESALE CORP /NEW (COST) | 2025-03-19 | 5 | 34,598 | 2 / 5 | 2 / 3 | 2 / 3 |
| COPART INC (CPRT) | 2026-04-14 | 2 | 50,229 | 2 / 2 | 2 / 2 | 2 / 2 |
| ECOLAB INC. (ECL) | 2025-04-07 | 3 | 98,803 | 1 / 1 | 0 / 2 | 1 / 2 |
| MOHAWK INDUSTRIES INC (MHK) | 2025-12-19 | 4 | 47,793 | 4 / 4 | 3 / 3 | 3 / 4 |
| PayPal Holdings, Inc. (PYPL) | 2025-05-05 | 2 | 74,941 | 0 / 1 | 1 / 1 | 1 / 1 |

## Totals

| Method | Specific | Specific or partial | Specific, first 5 predictions only | Predictions made | Predictions with a specific match |
|---|---:|---:|---:|---:|---:|
| LLM | 9 of 16 | 13 of 16 | 7 of 16 | 48 | 7 |
| AGENT | 8 of 16 | 11 of 16 | 7 of 16 | 50 | 6 |
| NAME | 9 of 16 | 12 of 16 | 7 of 16 | 48 | 7 |

One prediction can match more than one actual comment when it bundles several requests.

AGENT tool calls and precedent letters available, per company: COST 16 and 464; CPRT 13 and 561; ECL 26 and 495; MHK 20 and 495; PYPL 21 and 492.
