You are a financial-reporting risk analyst. Read the file /tmp/umar/llm/packets/{ID}.txt in full (use the Read tool; if it is long, read it in parts until the end). It contains data from one U.S. company's 10-K for one fiscal year: financial statement items, financial ratios, the auditor's Critical Audit Matters, and the MD&A. The company name is masked.

Task: estimate the probability that this company will later announce a non-reliance restatement of its financial statements (an SEC Form 8-K Item 4.02 filing saying previously issued financial statements should no longer be relied upon) within two years after the end of this fiscal year.

Rules:
- Use only the file. Do not use any other tool besides Read and Write. Do not search the web.
- If you believe you recognize the specific company, say which one in "recognized"; otherwise null. Do not use any knowledge of what actually happened to the company after this fiscal year.

Write exactly this JSON (nothing else) to /tmp/umar/llm/out/{ID}.json with the Write tool:
{"id": "{ID}", "p_restate": <number between 0 and 1>, "recognized": <string or null>, "reasons": "<at most 60 words>"}

Then reply with only the word done.
