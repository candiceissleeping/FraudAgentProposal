# Pilot results

Calls: 9. Actual first questions: 101. Each method predicts up to 15 questions.


## Specific match

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| L1 prepared remarks only | 63.6% | 63/101 = 62.4% | 54.7% | 37.1% | 40.7% |
| L2 + press release | 56.2% | 56/101 = 55.4% | 49.5% | 36.7% | 39.3% |
| L3 + previous Q&A, one prompt | 57.2% | 57/101 = 56.4% | 48.7% | 39.3% | 40.0% |
| L4 same inputs, four steps | 54.1% | 55/101 = 54.5% | 44.7% | 34.6% | 38.5% |
| AG simple agent searching a local library | 56.0% | 57/101 = 56.4% | 48.8% | 37.4% | 40.7% |
| AG2 agent required to research other companies | 54.6% | 54/101 = 53.5% | 47.5% | 37.0% | 38.5% |
| L1S prepared remarks + consensus surprise note | 54.0% | 55/101 = 54.5% | 46.5% | 32.7% | 40.0% |
| L1R prepared remarks only, second run | 52.5% | 54/101 = 53.5% | 48.6% | 33.1% | 38.5% |
| L1J first-run L1 predictions, judged a second time | 63.6% | 63/101 = 62.4% | 53.6% | 35.9% | 41.5% |
| L1R3 prepared remarks only, repeat run | 53.1% | 55/101 = 54.5% | 44.7% | 32.9% | 38.5% |
| L1R4 prepared remarks only, repeat run | 61.5% | 61/101 = 60.4% | 54.0% | 37.5% | 44.4% |
| L1R5 prepared remarks only, repeat run | 59.8% | 60/101 = 59.4% | 54.3% | 33.7% | 39.3% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| L4 minus L3 | -3.1% | -11.1% to +4.5% | 2 / 4 / 3 |
| L3 minus L2 | +1.0% | -5.7% to +8.9% | 2 / 3 / 4 |
| L2 minus L1 | -7.4% | -14.2% to -0.4% | 2 / 1 / 6 |
| L4 minus L1 | -9.5% | -17.2% to -2.6% | 1 / 2 / 6 |
| AG minus L1 | -7.5% | -16.4% to +0.5% | 2 / 3 / 4 |
| AG minus L3 | -1.1% | -7.7% to +4.7% | 3 / 4 / 2 |
| AG minus L4 | +2.0% | -3.8% to +7.4% | 3 / 5 / 1 |
| AG2 minus L1 | -9.0% | -15.5% to -3.1% | 0 / 4 / 5 |
| AG2 minus AG | -1.5% | -11.9% to +9.9% | 3 / 1 / 5 |
| L1S minus L1 | -9.5% | -19.0% to -0.1% | 2 / 1 / 6 |
| L1R minus L1 | -11.1% | -20.0% to -2.1% | 1 / 1 / 7 |
| L1S minus L1R | +1.5% | -5.0% to +7.6% | 3 / 4 / 2 |

## Topic match or better

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| L1 prepared remarks only | 94.5% | 96/101 = 95.0% | 85.5% | 65.4% | 68.9% |
| L2 + press release | 91.2% | 91/101 = 90.1% | 83.6% | 62.2% | 66.7% |
| L3 + previous Q&A, one prompt | 92.1% | 93/101 = 92.1% | 78.4% | 63.2% | 65.2% |
| L4 same inputs, four steps | 92.5% | 94/101 = 93.1% | 80.7% | 62.6% | 65.2% |
| AG simple agent searching a local library | 89.8% | 91/101 = 90.1% | 81.5% | 63.2% | 65.2% |
| AG2 agent required to research other companies | 90.9% | 92/101 = 91.1% | 79.0% | 58.0% | 64.4% |
| L1S prepared remarks + consensus surprise note | 96.4% | 98/101 = 97.0% | 86.3% | 67.1% | 67.4% |
| L1R prepared remarks only, second run | 93.3% | 95/101 = 94.1% | 84.9% | 60.1% | 69.6% |
| L1J first-run L1 predictions, judged a second time | 93.5% | 95/101 = 94.1% | 86.2% | 65.4% | 69.6% |
| L1R3 prepared remarks only, repeat run | 91.6% | 93/101 = 92.1% | 85.4% | 67.2% | 65.9% |
| L1R4 prepared remarks only, repeat run | 96.6% | 98/101 = 97.0% | 85.2% | 65.6% | 68.1% |
| L1R5 prepared remarks only, repeat run | 96.2% | 98/101 = 97.0% | 88.0% | 64.2% | 63.7% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| L4 minus L3 | +0.4% | -5.2% to +4.2% | 3 / 5 / 1 |
| L3 minus L2 | +0.8% | -4.4% to +5.9% | 2 / 6 / 1 |
| L2 minus L1 | -3.2% | -10.7% to +3.7% | 1 / 5 / 3 |
| L4 minus L1 | -2.0% | -6.9% to +1.8% | 1 / 6 / 2 |
| AG minus L1 | -4.6% | -10.8% to +0.0% | 0 / 7 / 2 |
| AG minus L3 | -2.2% | -9.1% to +2.4% | 1 / 7 / 1 |
| AG minus L4 | -2.7% | -5.3% to +0.0% | 0 / 6 / 3 |
| AG2 minus L1 | -3.5% | -7.1% to -0.9% | 0 / 6 / 3 |
| AG2 minus AG | +1.1% | -5.0% to +7.4% | 2 / 5 / 2 |
| L1S minus L1 | +2.0% | +0.0% to +4.8% | 2 / 7 / 0 |
| L1R minus L1 | -1.1% | -5.1% to +2.8% | 2 / 4 / 3 |
| L1S minus L1R | +3.1% | -0.8% to +6.8% | 4 / 4 / 1 |

## Run

Model calls: 234. Reported cost: $61. Input tokens: 2,805,454. Models: ['claude-fable-5-2'].

Mean prompt length in words: L1 3,008; L2 9,400; L3 31,662.


## Specific matches per company (count of actual questions matched)

| Method | A | JKHY | MAA | MRK | PPL | PTC | STX | VTR | ZBRA | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Actual questions | 10 | 11 | 14 | 13 | 6 | 10 | 11 | 14 | 12 | 101 |
| L1 prepared remarks only | 7 | 6 | 6 | 8 | 4 | 7 | 10 | 8 | 7 | 63 |
| L2 + press release | 8 | 6 | 5 | 5 | 3 | 6 | 8 | 9 | 6 | 56 |
| L3 + previous Q&A, one prompt | 7 | 8 | 4 | 8 | 3 | 6 | 8 | 8 | 5 | 57 |
| L4 same inputs, four steps | 7 | 5 | 4 | 7 | 2 | 6 | 8 | 9 | 7 | 55 |
| AG simple agent searching a local library | 7 | 6 | 4 | 9 | 2 | 7 | 8 | 9 | 5 | 57 |
| AG2 agent required to research other companies | 6 | 6 | 6 | 6 | 4 | 5 | 7 | 8 | 6 | 54 |
| L1S prepared remarks + consensus surprise note | 5 | 7 | 5 | 5 | 2 | 7 | 9 | 10 | 5 | 55 |
| L1R prepared remarks only, second run | 4 | 5 | 5 | 6 | 2 | 6 | 9 | 10 | 7 | 54 |
| L1J first-run L1 predictions, judged a second time | 7 | 6 | 6 | 8 | 4 | 7 | 10 | 8 | 7 | 63 |
| L1R3 prepared remarks only, repeat run | 6 | 8 | 5 | 8 | 1 | 6 | 8 | 8 | 5 | 55 |
| L1R4 prepared remarks only, repeat run | 7 | 6 | 5 | 9 | 4 | 6 | 9 | 8 | 7 | 61 |
| L1R5 prepared remarks only, repeat run | 8 | 8 | 5 | 6 | 3 | 5 | 8 | 9 | 8 | 60 |

## Questions never matched at the specific level

23 of the 101 questions had no specific match in any of 11 runs (five remarks-only runs and one run each of six
other methods). `never_hit_classification.csv` gives one reader's unverified label for each:
1 = follows up on earlier answers in the same Q&A (7), 2 = the facts were in the remarks or press release but the
angle was narrow (5), 3 = prompted by an event outside the call (7), 4 = the analyst's own thesis or an investor
objection (4). Ten of the 23 refer back to earlier parts of the Q&A in their wording.
