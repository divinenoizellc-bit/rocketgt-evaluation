import pandas as pd, numpy as np, json, glob
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
for sport in ('nba','nhl'):
    print('='*110); print(sport.upper())
    files = sorted(glob.glob(str(R/f'{sport}_daily/picks/*.{sport_csv}' if False else str(R/f'{sport}_daily/picks/*.csv'))))
    print('picks csv count', len(files))
    for f in files:
        p = Path(f)
        try:
            df = pd.read_csv(p)
        except Exception as e:
            print(' ', p.name, 'READ ERR', e); continue
        print('--', p.name, 'rows', len(df), 'cols', len(df.columns))
        print('   cols:', list(df.columns)[:18])
        print('   dtypes head', {c:str(t) for c,t in list(df.dtypes.items())[:8]})
    # latest_plays
    lp = json.loads((R/f'{sport}_daily/picks/latest_plays.json').read_text(encoding='utf-8-sig'))
    print('latest_plays.json type', type(lp).__name__, 'keys' , list(lp.keys())[:12] if isinstance(lp,dict) else len(lp))
    print(json.dumps(lp, indent=1)[:2500])
