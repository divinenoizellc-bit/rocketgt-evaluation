import json, sys
from pathlib import Path
ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
reports = {
 "mlb":"staging/mlb_pipeline/out/backtest_report.json",
 "nhl":"staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_report.json",
 "nfl":"staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_report.json",
 "nfl_early":"staging/nfl_pipeline/runs/NFL-v1-20261012T064120Z/backtest_report.json",
 "cbb":"staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_report.json",
 "cfb":"staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_report.json",
}
KEYS_WANTED = ("summary","epochs","all_quote_calibration","selected_bet_calibration","sign_off","role","eligible_heldout_quotes","by_season")
out=[]
for k,rel in reports.items():
    p=ROOT/rel
    d=json.loads(p.read_text(encoding='utf-8-sig'))
    out.append("="*120); out.append(f"### {k}  ({p})")
    for kk,vv in d.items():
        if kk=="markets": continue
        out.append(f"-- {kk}: {json.dumps(vv, indent=1)[:2500]}")
    mk=d.get("markets",{})
    if isinstance(mk,dict):
        for mname,mv in mk.items():
            out.append(f"\n>>> MARKET {mname}")
            for kk in KEYS_WANTED:
                if kk in mv:
                    out.append(f"  {kk} = {json.dumps(mv[kk], indent=1)}")
            extra={kk:vv for kk,vv in mv.items() if kk not in KEYS_WANTED}
            if extra: out.append(f"  other = {json.dumps(extra, indent=1)[:1200]}")
    elif isinstance(mk,list):
        for mv in mk:
            out.append(f"\n>>> MILESTONE {mv.get('milestone')}")
            out.append(json.dumps(mv, indent=1)[:3000])
txt="\n".join(out)
Path(r"C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\report_dump.txt").write_text(txt, encoding='utf-8')
print("wrote", len(txt), "chars")
