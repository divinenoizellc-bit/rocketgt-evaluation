import pandas as pd, sys
from pathlib import Path
ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
paths = {
 "mlb":"staging/mlb_pipeline/out/backtest_predictions.csv",
 "nhl":"staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv",
 "nfl":"staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv",
 "cbb":"staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv",
 "cfb":"staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv",
}
for k,rel in paths.items():
    p=ROOT/rel
    print("="*110); print(k.upper(), p.name, round(p.stat().st_size/1e6,2),"MB")
    hdr = pd.read_csv(p, nrows=0)
    print("columns:", len(hdr.columns))
    print(list(hdr.columns))
