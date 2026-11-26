import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
runs = {
 'nhl': (R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z', 'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_report.json'),
 'nfl': (R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z', 'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_report.json'),
 'cbb': (R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z', 'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_report.json'),
 'cfb': (R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z', 'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_report.json'),
}
for k,(d,rep) in runs.items():
    r = json.loads((R/rep).read_text(encoding='utf-8-sig'))
    p = r['protocol']
    g = pd.read_csv(d/'games.csv', low_memory=False, usecols=['event_id','date','season','season_type','playoff'])
    g['dt']=pd.to_datetime(g['date'], errors='coerce')
    print('='*110); print(k.upper())
    roles = {}
    for s in p.get('warmup_source_seasons',[]) or []: roles[str(s)]='warmup'
    for s in p.get('train_source_seasons',[]) or []: roles[str(s)]='train'
    for s in p.get('development_source_seasons',[]) or []: roles[str(s)]='dev'
    for s in p.get('heldout_source_seasons',[]) or []: roles[str(s)]='heldout'
    g['role']=g['season'].astype(str).map(roles).fillna('OTHER')
    summ = g.groupby(['role','season'])['dt'].agg(['size','min','max'])
    print(summ.to_string())
    # chronology: max dev date vs min heldout date; count heldout games before max dev
    devmax = g.loc[g['role']=='dev','dt'].max()
    held = g[g['role']=='heldout']
    print('dev last date:', devmax, '| heldout first date:', held['dt'].min(),
          '| heldout games dated <= dev last date:', int((held['dt']<=devmax).sum()), 'of', len(held))
    if (held['dt']<=devmax).sum():
        print(held.loc[held['dt']<=devmax].groupby('season')['dt'].agg(['size','min','max']).to_string())
    # train vs dev overlap
    trmax = g.loc[g['role']=='train','dt'].max()
    print('train last:', trmax, '| dev first:', g.loc[g['role']=='dev','dt'].min(),
          '| dev games <= train last:', int((g.loc[g['role']=='dev','dt']<=trmax).sum()))
    # warmup before train?
    print('warmup last:', g.loc[g['role']=='warmup','dt'].max(), '| train first:', g.loc[g['role']=='train','dt'].min())
    print('OTHER seasons in games.csv:', g.loc[g['role']=='OTHER'].groupby('season')['dt'].agg(['size','min','max']).to_dict())
