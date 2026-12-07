# Pilot results

Calls: 9. Actual first questions: 101. Each method predicts up to 15 questions.


## Specific match

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| L1 prepared remarks only | 63.6% | 63/101 = 62.4% | 54.7% | 37.1% | 40.7% |
| L2 + press release | 56.2% | 56/101 = 55.4% | 49.5% | 36.7% | 39.3% |
| L3 + previous Q&A, one prompt | 57.2% | 57/101 = 56.4% | 48.7% | 39.3% | 40.0% |
| L4 same inputs, four steps | 54.1% | 55/101 = 54.5% | 44.7% | 34.6% | 38.5% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| L4 minus L3 | -3.1% | -11.1% to +4.5% | 2 / 4 / 3 |
| L3 minus L2 | +1.0% | -5.7% to +8.9% | 2 / 3 / 4 |
| L2 minus L1 | -7.4% | -14.2% to -0.4% | 2 / 1 / 6 |
| L4 minus L1 | -9.5% | -17.2% to -2.6% | 1 / 2 / 6 |

## Topic match or better

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| L1 prepared remarks only | 94.5% | 96/101 = 95.0% | 85.5% | 65.4% | 68.9% |
| L2 + press release | 91.2% | 91/101 = 90.1% | 83.6% | 62.2% | 66.7% |
| L3 + previous Q&A, one prompt | 92.1% | 93/101 = 92.1% | 78.4% | 63.2% | 65.2% |
| L4 same inputs, four steps | 92.5% | 94/101 = 93.1% | 80.7% | 62.6% | 65.2% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| L4 minus L3 | +0.4% | -5.2% to +4.2% | 3 / 5 / 1 |
| L3 minus L2 | +0.8% | -4.4% to +5.9% | 2 / 6 / 1 |
| L2 minus L1 | -3.2% | -10.7% to +3.7% | 1 / 5 / 3 |
| L4 minus L1 | -2.0% | -6.9% to +1.8% | 1 / 6 / 2 |

## Run

Model calls: 99. Reported cost: $28. Input tokens: 2,151,464. Models: ['claude-fable-5-2'].

Mean prompt length in words: L1 3,008; L2 9,400; L3 31,662.


## Specific matches per company (count of actual questions matched)

| Method | A | JKHY | MAA | MRK | PPL | PTC | STX | VTR | ZBRA | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Actual questions | 10 | 11 | 14 | 13 | 6 | 10 | 11 | 14 | 12 | 101 |
| L1 prepared remarks only | 7 | 6 | 6 | 8 | 4 | 7 | 10 | 8 | 7 | 63 |
| L2 + press release | 8 | 6 | 5 | 5 | 3 | 6 | 8 | 9 | 6 | 56 |
| L3 + previous Q&A, one prompt | 7 | 8 | 4 | 8 | 3 | 6 | 8 | 8 | 5 | 57 |
| L4 same inputs, four steps | 7 | 5 | 4 | 7 | 2 | 6 | 8 | 9 | 7 | 55 |
