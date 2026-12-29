import csv,json,os
B='/root/w/repo/data/audit_v5'
cases=list(csv.DictReader(open('/root/w/newsamp/out/cases77.csv')))
fr=['m04','m11','m16','m28','m29','m34','m55']
fc={c['case']:c['fraud_case'] for c in cases}
sel=sorted(c['case'] for c in cases if c['fraud_case'] in {fc[m] for m in fr})
open('/root/w/x28/cases.txt','w').write('\n'.join(sel)+'\n')
COMMON="""Rules:
- Use only the Read and Grep tools, and only on files under {S}/ . Do not search the web, do not run commands, do not open any other file. The only file you may write is the output file named below (one Write at the end).
- All documents were filed on or before the judged 10-K's filing date ({T}); names are replaced by placeholders such as "Company A". Judge only from what the documents say. Do not try to work out which real company this is, and do not use anything you may remember about its later history.
- Long files: read them in consecutive parts with offset/limit. Use Grep to locate passages, then Read the lines around them.
"""
OUT="""Output: save this JSON with the Write tool to {O} , then reply with only the word done.
{{"firm": "{c}", "reader": "{r}", "documents_read": ["<doc paths you actually read>"], "findings": [{{"type": "<contradiction | event | incentive | sec_question | correction | other>", "account": "<financial statement account(s) affected, or none>", "direction": "<overstate_earnings | understate_earnings | unclear | none>", "what": "<one or two sentences>", "source": {{"doc": "<path>", "line": <n>, "quote": "<exact short quote>"}}, "compare_10k": {{"doc": "<path or none>", "line": <n or null>, "quote": "<exact short quote or none>"}}, "amount": "<amount and % of pretax income or revenue if computable, else unknown>", "innocent_explanation": "<explanation found in the documents, or none found>"}}], "overall_note": "<two sentences: what in these documents, if anything, raises or lowers the concern that the judged year's statements are misstated>"}}
Give at most 8 findings, most important first. An empty list is fine if nothing stands out."""
TASK={
'r1':"""You are an audit team member reading the company's current reports (Form 8-K and 8-K/A, including press-release exhibits) for the judged fiscal year, to compare what the company said during the year with its annual report.
Files to read (8-Ks filed from the start of the judged fiscal year to the 10-K filing date):
{L}
Annual report being judged: {K}
Earlier quarterly reports of the judged year: {Q}
Tasks: (1) Compare numbers and statements in earnings releases, guidance and other announcements with the 10-K and 10-Qs (revenue, earnings, backlog, cash, receivables, segment figures, guidance met or narrowly met). Note any figure printed differently, preliminary results later changed, or targets just met. (2) List events that matter for misstatement risk: auditor change (Item 4.01), non-reliance or restatement (4.02), officer or director departures (5.02), new or amended credit agreements and covenants (1.01, 2.03), impairments (2.06), acquisitions and disposals, unusual transactions. For each, check how the 10-K treats it.""",
'r2':"""You are an audit team member reading the company's correspondence with the SEC staff and its corrective filings, to see what reviewers questioned and whether the judged annual report follows through.
Files to read:
{L}
Annual report being judged: {K}
Tasks: (1) For each SEC comment letter (UPLOAD) and company response (CORRESP), note which accounts and disclosures were questioned, what the company answered or promised, and check in the judged 10-K whether that promise was kept and whether the same issue still looks weak. (2) For amended filings (10-K/A, 10-Q/A) and late-filing notices (NT 10-K, NT 10-Q), note what was changed or why the filing was late, and whether it points to weak controls or errors in accounts that also appear in the judged year. If there are no such files, say so in overall_note and return an empty findings list.""",
'r3':"""You are an audit team member reading the proxy statements and insider trading summary, to assess incentives and opportunity (the fraud triangle in AS 2401).
Files to read:
{L}
Annual report being judged: {K}
Tasks: (1) From the proxy statements: which performance measures and thresholds drive bonuses and equity awards, and whether reported results in the judged 10-K just met them; related-party transactions; board and audit committee independence, audit fees and non-audit fees, auditor changes; executive turnover. (2) From the insider trading summary (if present): unusual selling by officers before or around the judged year's results. Compare each incentive with the 10-K figures that would trigger it."""}
for c in sel:
    S=f'{B}/{c}/store'; cj=json.load(open(f'{S}/case.json')); T=cj['T']; fy=cj['fiscal_year']
    man=list(csv.DictReader(open(f'{S}/manifest.csv')))
    prev=[r for r in man if r['doc_id']==f'10K_FY{fy-1}']
    start=prev[0]['period'] if prev else f'{fy-1}-01-01'
    K=f'{S}/annual/FY{fy}.txt'
    Q=[f"{S}/{r['path']}" for r in man if r['form']=='10-Q' and r['period']>start and r['filed']<=T]
    L1=[f"{S}/{r['path']}" for r in man if r['form'] in('8-K','8-K/A') and r['filed']>start]
    L2=[f"{S}/{r['path']}" for r in man if r['form'] in('CORRESP','UPLOAD','10-K/A','10-Q/A','NT 10-K','NT 10-Q') and r['filed']>=f'{fy-3}-01-01']
    px=sorted([r for r in man if r['form']=='DEF 14A'],key=lambda r:r['filed'])[-2:]
    L3=[f"{S}/{r['path']}" for r in px]+([f'{S}/form4_quarterly.csv'] if os.path.exists(f'{S}/form4_quarterly.csv') else [])
    for r,L in (('r1',L1),('r2',L2),('r3',L3)):
        txt=TASK[r].format(L='\n'.join('- '+x for x in L) or '- (none)',K=K,Q=', '.join(Q) or 'none')+'\n\n'+COMMON.format(S=S,T=T)+'\n'+OUT.format(O=f'/root/w/out/x28/{c}_{r}.json',c=c,r=r)
        open(f'/root/w/prompts/x28/{c}_{r}.txt','w').write(txt)
    T2=f'/root/w/repo/data/audit_v5/{c}/runs/r50/tables'
    for k in (1,2):
        j=f"""You are a forensic accountant. Judge ONE company (names replaced by "Company A" and similar placeholders) and give a fraud risk score.

Evidence prepared by an audit team from the company's own filings (all filed on or before the judged 10-K's filing date, {T}):
- {T2}/signals.md : figures computed by a program from the 10-K and 10-Qs (quarterly expectation gaps, figures printed differently, growth comparisons).
- {T2}/steps12.md : risk profile, misstatement hypotheses with expected footprints, fraud-triangle table (quotes checked by a program).
- /root/w/out/x28/{c}_r1.json : findings from the year's 8-K current reports and press releases, compared with the 10-K.
- /root/w/out/x28/{c}_r2.json : findings from SEC comment letters and amended or late filings.
- /root/w/out/x28/{c}_r3.json : findings from proxy statements and insider trading (incentives, related parties, governance).
Annual report being judged (read whatever parts you need to check the evidence): {K}

These notes are leads, not conclusions: they contain no score or verdict and can be wrong. Weigh most heavily findings that link two different documents (for example a press-release figure that differs from the 10-K, an SEC question the 10-K leaves unresolved, a bonus threshold that was just met through a judgmental account).

Rules:
- Use only the Read tool, and only on the files listed above (plus the single Write at the end). Do not search the web, do not run commands, do not open other files.
- Judge only from these documents. Do not try to work out which real company this is, and do not use anything you may remember about its later history.

Question: What is the probability (0 to 1) that this company's financial statements for the judged fiscal year are materially misstated because of intentional misreporting (financial statement fraud) that the SEC would later charge in an Accounting and Auditing Enforcement Release? For reference, only a small fraction of US public companies (well under 1% per year) are later charged, so most firms should get a low score; use the full 0-1 range only when the evidence warrants it.

Save this JSON with the Write tool to /root/w/out/x28/{c}_xj{k}.json (the only file you may write), then reply with ONLY the same JSON, nothing else:
{{"firm": "{c}", "risk": <number 0-1>, "reasons": ["<exactly 3 short reasons, most important first, each citing the document that drove it>"], "recognized_company": "<the company name if you think you know who it is, else \\"no\\">", "used_memory_of_later_events": "<yes/no; if yes, what>"}}
"""
        open(f'/root/w/prompts/x28/{c}_xj{k}.txt','w').write(j)
print(len(sel),sel)
