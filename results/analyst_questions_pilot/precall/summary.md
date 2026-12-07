# Pilot results

Calls: 9. Actual first questions: 101. Each method predicts up to 15 questions.


## Specific match

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| A repeat previous quarters | 29.3% | 29/101 = 28.7% | 26.5% | 8.5% | 21.5% |
| B model, press release only | 50.8% | 49/101 = 48.5% | 49.0% | 34.5% | 31.9% |
| C model, everything in one prompt | 53.0% | 52/101 = 51.5% | 44.5% | 34.7% | 34.1% |
| D four-step pipeline | 46.2% | 47/101 = 46.5% | 42.5% | 33.5% | 33.3% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| D minus C | -6.7% | -14.8% to -0.5% | 1 / 3 / 5 |
| C minus B | +2.1% | -7.8% to +12.6% | 4 / 0 / 5 |
| D minus B | -4.6% | -18.6% to +7.2% | 4 / 0 / 5 |
| B minus A | +21.5% | +11.3% to +32.1% | 7 / 2 / 0 |
| D minus A | +16.9% | +5.9% to +26.5% | 7 / 1 / 1 |

## Topic match or better

| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |
|---|---|---|---|---|---|
| A repeat previous quarters | 63.0% | 63/101 = 62.4% | 59.1% | 30.6% | 53.6% |
| B model, press release only | 95.4% | 96/101 = 95.0% | 84.7% | 60.0% | 60.7% |
| C model, everything in one prompt | 89.8% | 91/101 = 90.1% | 80.9% | 58.0% | 59.3% |
| D four-step pipeline | 85.3% | 86/101 = 85.1% | 77.0% | 59.8% | 61.5% |

| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |
|---|---|---|---|
| D minus C | -4.5% | -9.4% to +0.3% | 1 / 4 / 4 |
| C minus B | -5.7% | -10.6% to -1.0% | 0 / 5 / 4 |
| D minus B | -10.2% | -15.2% to -4.0% | 1 / 1 / 7 |
| B minus A | +32.5% | +26.2% to +39.4% | 9 / 0 / 0 |
| D minus A | +22.3% | +15.2% to +29.5% | 8 / 1 / 0 |

## Run

Model calls: 122. Reported cost: $48. Input tokens: 3,511,654. Models: ['claude-fable-5-2'].

Mean prompt length in words: B 6,406; C 46,274; D1 8,796; D2 28,652; D3 12,675.


## Specific matches per company (count of actual questions matched)

| Method | A | JKHY | MAA | MRK | PPL | PTC | STX | VTR | ZBRA | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Actual questions | 10 | 11 | 14 | 13 | 6 | 10 | 11 | 14 | 12 | 101 |
| A repeat previous quarters | 4 | 2 | 3 | 4 | 2 | 2 | 5 | 3 | 4 | 29 |
| B model, press release only | 6 | 6 | 4 | 4 | 4 | 7 | 7 | 7 | 4 | 49 |
| C model, everything in one prompt | 7 | 5 | 3 | 7 | 3 | 6 | 9 | 5 | 7 | 52 |
| D four-step pipeline | 7 | 4 | 3 | 6 | 1 | 6 | 8 | 6 | 6 | 47 |
