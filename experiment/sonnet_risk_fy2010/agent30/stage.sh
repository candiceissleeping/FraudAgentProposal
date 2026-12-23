# usage: stage.sh <stage> <case...>   stages: prep | s1 | s2 | judge | finish
cd ~/w/repo; export SEC_UA="academic-research fraud-study admin@example.org"
st=$1; shift
H="Working directory: run every command as 'cd /root/w/repo && ...'."
for c in "$@"; do
  case $st in
  prep)
    cik=$(python3 -I -c "import json;print(json.load(open('data/audit_v5/$c/external/case.json'))['cik'])")
    t=$(python3 -I -c "import json;print(json.load(open('data/audit_v5/$c/external/case.json'))['fiscal_year'])")
    python3 -I ~/w/s/augment.py $c | cut -c1-120
    python3 -m experiment.audit_v5.build $c --cik $cik --t $t --store-only | tail -1
    rm -rf data/audit_v5/$c/runs/r50
    for k in qtr nonfin; do (echo "$H"; echo; python3 -m experiment.audit_v5.tables prompt $k $c r50) > ~/w/prompts/${c}_$k.txt; done ;;
  s1)
    python3 -m experiment.audit_v5.tables build $c r50 > /dev/null 2>&1 || echo "$c tables build FAILED"
    python3 -m experiment.audit_v5.judge_simple signals $c r50 | tail -1
    (echo "$H"; echo; python3 -m experiment.audit_v5.steps12 prompt 1 $c r50) > ~/w/prompts/${c}_step1.txt ;;
  s2)
    (echo "$H"; echo; python3 -m experiment.audit_v5.steps12 prompt 2 $c r50) > ~/w/prompts/${c}_step2.txt ;;
  judge)
    python3 -m experiment.audit_v5.steps12 check $c r50 | tail -1
    for k in 1 2; do (echo "$H"; echo; python3 -m experiment.audit_v5.judge_simple prompt $c r50 $k --s12) > ~/w/prompts/${c}_judge$k.txt; done ;;
  finish)
    for k in 1 2; do python3 -m experiment.audit_v5.judge_simple check $c r50 $k --s12 | tail -1; done ;;
  esac
done
