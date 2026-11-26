import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
for sport, fn in (('nba','2026-11-11_nba.csv'), ('nhl','2026-11-11_nhl.csv')):
    p = R/f'{sport}_daily/picks/{fn}'
    df = pd.read_csv(p, low_memory=False)
    print('='*100); print(sport.upper(), fn, 'rows', len(df))
    print('columns:', list(df.columns))
    print(df.head(3).to_string())
    # numeric filters
    for c in ('decimal','price','ev','cal_hit_prob','gap_prob','gap_pts'):
        if c in df.columns:
            v = pd.to_numeric(df[c], errors='coerce')
            print('  %-12s n=%d min=%.4f med=%.4f max=%.4f  | <1.80(decimal) or <0.01(ev):' % (c, v.notna().sum(), v.min(), v.median(), v.max()),
                  int(((v<1.80-1e-9).sum() if c=='decimal' else (v<0.01-1e-12).sum())))
    # md header
    md = R/f'{sport}_daily/picks/{fn.replace(".csv",".md")}'
    if md.exists():
        print('  MD head:', ' | '.join(md.read_text(encoding='utf-8', errors='replace').splitlines()[:8]))
# NHL cumulative: any row with decimal < 1.80 or ev<1%?
for sport in ('nba','nhl'):
    import glob
    A = pd.concat([pd.read_csv(f, low_memory=False) for f in glob.glob(str(R/f'{sport}_daily/picks/*.csv')) if '.bak' not in f], ignore_index=True)
    dec = pd.to_numeric(A.get('decimal'), errors='coerce'); ev = pd.to_numeric(A.get('ev'), errors='coerce')
    print(sport.upper(), 'all picks: rows', len(A), '| decimal<1.80:', int((dec<1.8-1e-9).sum()), '| ev<1%:', int((ev<0.01-1e-12).sum()), '| any pass col:', 'pass' in A.columns, '| bet_status nulls:', int(A['bet_status'].isna().sum()))
