# Where analysts' questions come from

Calls: 12 (AAPL, COST, MSFT; the four most recent calls of each in the dataset). Analyst question turns: 218. Separate questions after splitting multi-part turns: 285. Labels are from one model pass; a second pass is used only to measure agreement.


## Primary source, by company

| | AAPL | COST | MSFT | Total |
|---|---|---|---|---|
| R today's prepared remarks | 45 (43%) | 65 (50%) | 19 (38%) | 129 (45%) |
| Q earlier in this Q&A | 12 (12%) | 19 (15%) | 5 (10%) | 36 (13%) |
| P company's earlier disclosures | 13 (12%) | 10 (8%) | 10 (20%) | 33 (12%) |
| E outside the company | 23 (22%) | 17 (13%) | 10 (20%) | 50 (18%) |
| A standing question or analyst's own view | 11 (11%) | 20 (15%) | 6 (12%) | 37 (13%) |
| Questions | 104 | 131 | 50 | 285 |
| Could be asked from the remarks alone | 60 (58%) | 90 (69%) | 26 (52%) | 176 (62%) |

## Primary source, by type of turn

| | first | follow_up | Total |
|---|---|---|---|
| R today's prepared remarks | 97 (49%) | 32 (36%) | 129 (45%) |
| Q earlier in this Q&A | 17 (9%) | 19 (22%) | 36 (13%) |
| P company's earlier disclosures | 24 (12%) | 9 (10%) | 33 (12%) |
| E outside the company | 32 (16%) | 18 (20%) | 50 (18%) |
| A standing question or analyst's own view | 27 (14%) | 10 (11%) | 37 (13%) |
| Questions | 197 | 88 | 285 |
| Could be asked from the remarks alone | 130 (66%) | 46 (52%) | 176 (62%) |

## Primary source, by position of the analyst in the queue

| | first third | middle third | last third | Total |
|---|---|---|---|---|
| R today's prepared remarks | 51 (49%) | 43 (45%) | 35 (41%) | 129 (45%) |
| Q earlier in this Q&A | 6 (6%) | 18 (19%) | 12 (14%) | 36 (13%) |
| P company's earlier disclosures | 12 (12%) | 10 (10%) | 11 (13%) | 33 (12%) |
| E outside the company | 23 (22%) | 16 (17%) | 11 (13%) | 50 (18%) |
| A standing question or analyst's own view | 12 (12%) | 9 (9%) | 16 (19%) | 37 (13%) |
| Questions | 104 | 96 | 85 | 285 |
| Could be asked from the remarks alone | 66 (63%) | 52 (54%) | 58 (68%) | 176 (62%) |

## Any use of each source (a question can draw on several)

| | AAPL | COST | MSFT | Total |
|---|---|---|---|---|
| R today's prepared remarks | 68 (65%) | 91 (69%) | 38 (76%) | 197 (69%) |
| Q earlier in this Q&A | 22 (21%) | 30 (23%) | 8 (16%) | 60 (21%) |
| P company's earlier disclosures | 29 (28%) | 29 (22%) | 15 (30%) | 73 (26%) |
| E outside the company | 32 (31%) | 28 (21%) | 17 (34%) | 77 (27%) |
| A standing question or analyst's own view | 23 (22%) | 37 (28%) | 12 (24%) | 72 (25%) |

## Checks

- Quoted anchors found word for word in the transcript: 165 of 165 questions labelled R or Q.
- Question turns that received a label: 212 of 218.
- Agreement between two passes, per question turn: primary source of the first question 194 of 212 (92%); remarks-alone flag 189 of 212 (89%).

## Notes

- The model was not given the earnings press release, so questions that cite a figure from that day's release
  (for example a segment's revenue change) are labelled P.
- One reader's unverified grouping of the 50 questions whose primary source is outside the company: government
  policy, regulation and court cases 15; industry, technology or supply-chain news 13; media reports or market
  talk about the company itself 11; actions or statements of competitors and peers 11.
- The six question turns without a label are greetings or thanks that passed the length filter.

## Can a news feed supply the outside events?

`news_check.csv` records, for each of the 50 questions whose primary source is outside the company, whether
RavenPack (Dow Jones and PR edition, company-level records with relevance of at least 75) had a headline about the
event within 90 days before the call, tagged to the same company. Verdicts are one reader's judgment after reading
the headlines (Y found, P related but not the specific point, N not found); the licensed headlines are not stored here.

| Company | Found | Related only | Not found |
|---|---|---|---|
| AAPL | 16 | 2 | 5 |
| COST | 3 | 1 | 13 |
| MSFT | 7 | 1 | 2 |
| Total | 26 | 4 | 20 |

| Kind of event | Found | Related only | Not found |
|---|---|---|---|
| Media reports about the company itself | 13 | 1 | 0 |
| Policy, regulation and court cases | 8 | 2 | 4 |
| Competitors and peers | 3 | 0 | 6 |
| Industry, technology and supply chain | 2 | 1 | 10 |

### Extended to every question whose primary source is not in the call

`news_check.csv` now also covers the questions labelled P (company's earlier disclosures) and A (standing question
or analyst's own view). For P and A the window runs up to 21:00 UTC on the call day, so it includes the newswire
flashes of that afternoon's earnings release; for E it ends the day before the call. No peer-company news was used.

| Primary source | Found | Related only | Not found |
|---|---|---|---|
| P company's earlier disclosures (33) | 8 | 11 | 14 |
| E outside the company (50) | 26 | 4 | 20 |
| A standing question or analyst's own view (37) | 7 | 9 | 21 |
| Total (120) | 41 | 24 | 55 |
