import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
m = pd.read_csv(R/'staging/mlb_pipeline/out/backtest_predictions.csv', low_memory=False)
print('MLB rows', len(m))
for fam, s in m.groupby('family'):
    print('--', fam, 'rows', len(s), '| unique p_over', s['p_over'].nunique(), '| unique mean_count_model', s['mean_count_model'].nunique(),
          '| unique line', s['line'].nunique(), '| unique over_decimal', s['over_decimal'].nunique())
    print('   corr(line,p_over)=%.4f' % s[['line','p_over']].corr().iloc[0,1], '| p_over range', s['p_over'].min(), s['p_over'].max())
    print('   first 5:', s[['date','line','over_decimal','under_decimal','mean_count_model','p_over','p_under','point_ev_over']].head(5).to_dict('records'))
# how many rows per event/period/kind
g = m.groupby(['event_id','period','quote_kind']).size()
print('groups', len(g), 'max rows/group', g.max(), 'groups>1', int((g>1).sum()))
print('unique events', m['event_id'].nunique())
# is p_over a function of mean_count_model and line?
print('\nrows with distinct p_over per family:')
print(m.groupby('family')['p_over'].agg(['nunique','min','max']).to_string())
# Compare to NHL pattern for sanity
n = pd.read_csv(R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv', low_memory=False)
for fam, s in n.groupby('family'):
    print('NHL', fam, 'unique p_over', s['p_over'].nunique(), 'unique mean', s['mean_count_model'].nunique(), 'corr', round(s[['line','p_over']].corr().iloc[0,1],3))
    break
