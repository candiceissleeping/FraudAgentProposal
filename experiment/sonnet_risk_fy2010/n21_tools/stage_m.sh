# usage: stage_m.sh prep <case...>   (other stages: use stage.sh)
cd ~/w/repo; export SEC_UA="academic-research fraud-study admin@example.org"
H="Working directory: run every command as 'cd /root/w/repo && ...'."
for c in "${@:2}"; do
  cik=$(python3 -I -c "import json;print(json.load(open('data/audit_v5/$c/external/case.json'))['cik'])")
  t=$(python3 -I -c "import json;print(json.load(open('data/audit_v5/$c/external/case.json'))['fiscal_year'])")
  rm -f data/audit_v5/$c/private/extra.json; python3 -I ~/w/s/augment.py $c | cut -c1-120
  python3 -I ~/w/s/fix_extra.py $c
  python3 ~/w/s/build_fix.py $c $cik $t 2>~/w/logs/${c}_fix.err | tail -1
  rm -rf data/audit_v5/$c/runs/r50
  for k in qtr nonfin; do (echo "$H"; echo; python3 -m experiment.audit_v5.tables prompt $k $c r50) > ~/w/prompts/${c}_$k.txt; done
done
