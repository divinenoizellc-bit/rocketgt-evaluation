import pandas as pd, numpy as np
from pathlib import Path
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 60)
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
runs = {
 'nhl': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z',
 'nfl': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z',
 'cbb': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z',
 'cfb': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z',
}
for k, d in runs.items():
    print('='*120); print(k.upper(), d.name)
    for fn in ('games.csv','quotes.csv','features.csv','backtest_bets.csv'):
        p = d/fn
        if not p.exists(): print(fn,'MISSING'); continue
        hdr = pd.read_csv(p, nrows=0)
        print(f'-- {fn}: {len(hdr.columns)} cols, {p.stat().st_size/1e6:.2f} MB')
        print('   ', list(hdr.columns))
    # row counts
    for fn in ('games.csv','quotes.csv','features.csv','backtest_bets.csv'):
        p = d/fn
        if p.exists():
            n = sum(1 for _ in open(p, 'rb')) - 1
            print(f'   rows {fn} = {n}')
