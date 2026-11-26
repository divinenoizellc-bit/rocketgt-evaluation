import pandas as pd, numpy as np, glob, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
summary = {}
for sport in ('nba','nhl'):
    print('='*100); print(sport.upper())
    files = sorted(glob.glob(str(R/f'{sport}_daily/picks/*.csv')))
    allr = []
    for f in files:
        p = Path(f)
        if '.bak' in p.name: continue
        df = pd.read_csv(p, low_memory=False)
        df['__file__'] = p.name
        allr.append(df)
    A = pd.concat(allr, ignore_index=True)
    print('files', len(allr), 'rows', len(A), 'cols', len(A.columns))
    print('cols:', [c for c in A.columns if c in ('pass','candidate','bet_status','model_version','decimal','ev','market','side','tier','reason','send_filter_json')])
    print('unique filenames row counts:', A.groupby('__file__').size().to_dict())
    for c in ('pass','candidate','bet_status','model_version','market','side','tier'):
        if c in A.columns:
            print(c, ':', A[c].value_counts(dropna=False).head(12).to_dict())
    if 'pass' in A.columns:
        P = A[A['pass'].astype(str).str.lower().isin(['true','1'])]
        print('pass rows:', len(P))
        if len(P):
            print('  decimal min/median:', P['decimal'].min(), P['decimal'].median(), '| dec<1.80:', int((P['decimal']<1.80-1e-9).sum()))
            print('  ev min/median:', P['ev'].min(), P['ev'].median(), '| ev<1%:', int((pd.to_numeric(P['ev'],errors='coerce')<0.01-1e-12).sum()))
            print('  by market/side:', P.groupby(['market','side']).size().to_dict())
            print('  n_pass per file:', P.groupby('__file__').size().to_dict())
    if 'market' in A.columns:
        print('market x side all rows:', A.groupby(['market','side']).size().to_dict())
    # candidate rows not passed reasons
    if 'reason' in A.columns:
        print('reason counts:', A['reason'].value_counts().head(10).to_dict())
print()
for sport in ('nba','nhl'):
    lp = json.loads((R/f'{sport}_daily/picks/latest_plays.json').read_text(encoding='utf-8-sig'))
    pl = lp.get('plays', [])
    print(sport.upper(), 'latest_plays: date', lp.get('date'), 'model', lp.get('model_version'), 'bet_status', lp.get('bet_status'),
          'n_plays', lp.get('n_plays'), 'n_pass', lp.get('n_pass'))
    passed = [x for x in pl if x.get('pass')]
    print('  passes:', len(passed), '| min decimal', min([x.get('decimal',9) for x in passed], default=None),
          '| min ev', min([x.get('ev',9) for x in passed], default=None),
          '| statuses', set(x.get('bet_status') for x in pl))
    print('  send_filter:', lp.get('send_filter'))
