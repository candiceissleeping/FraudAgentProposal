import csv,re,json
C=list(csv.DictReader(open('/root/w/repo/experiment/sonnet_risk_fy2010/data/n21/cases77.csv')))
P={}
for p in csv.DictReader(open('/root/w/peer/peers.csv')): P.setdefault(p['group'],[]).append(p)
LV={'sic4':'same 4-digit industry code','sic3':'same 3-digit industry group','sic2':'same 2-digit industry division','sic4>3x':'same 4-digit industry code, more than 3x size difference','sic3>3x':'same 3-digit industry group, more than 3x size difference'}
for c in C:
    m=c['case']; g=c['fraud_case']; tb=open(f'/root/w/peer/table_{g}.md').read()
    lv=', '.join(f"{LV[p['level']]}" for p in P[g])
    lvc={}
    for p in P[g]: lvc[LV[p['level']]]=lvc.get(LV[p['level']],0)+1
    head=("# Industry peer comparison\n\n"
      f"Five other US public companies in the same industry as the judged company, chosen by industry code and total assets (closest size first; ideally within 3x), for the same fiscal year. "
      "Peer companies are not named. Their figures come from their own SEC XBRL financial data for that fiscal year and the prior year; 'n/a' or a missing row means too few peers reported the item. "
      "Match: " + "; ".join(f"{n} peer(s): {k}" for k,n in lvc.items()) + ".\n\n"
      "Use this table only as a benchmark: compute the judged company's own figures from its 10-K and compare them with the peers. "
      "Being unusual relative to peers is a reason to look closer, not proof of misreporting.\n\n")
    open(f'/root/w/peer/tables/{m}.md','w').write(head+tb)
    d=open(f'/root/w/prompts/{m}_direct.txt').read()
    d=d.replace("The first file is the annual report","The industry peer table is listed last.\nThe first file is the annual report",1)
    files_end=d.index("The industry peer table")
    d=d[:files_end]+f"- /root/w/peer/tables/{m}.md\n"+d[files_end:]
    d=d.replace("(plus the single Write at the end)","(plus the single Write at the end); read the peer table in full")
    d=d.replace("Judge only from what the filings say.","Judge only from what the filings and the peer table say.")
    d=d.replace(f"/root/w/out/n21/{m}_direct.json",f"/root/w/out/p31/{m}_peer.json")
    assert f"/root/w/out/p31/{m}_peer.json" in d and 'peer/tables' in d
    open(f'/root/w/prompts/p31/{m}_peer.txt','w').write(d)
print(len(C))
