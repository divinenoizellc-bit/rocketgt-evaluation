import pandas as pd, numpy as np, json
from pathlib import Path
from scipy.stats import nbinom
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
m = pd.read_csv(R/'staging/mlb_pipeline/out/backtest_predictions.csv', low_memory=False)
m['io']=1/m['over_decimal']; m['iu']=1/m['under_decimal']; m['q_mkt']=m['io']/(m['io']+m['iu'])
s = m[m['family']=='fg_open'].copy()
print('fg_open rows', len(s), 'dates', s['date'].nunique())
g = s.groupby(['date','over_decimal','under_decimal'])['p_over'].nunique()
print('groups (date,price-pair):', len(g), 'max unique p_over:', g.max(), 'mean:', round(g.mean(),3), 'share groups>1:', round((g>1).mean(),3))
# within-date: does p_over vary with line? pick a date with many rows
d = s[s['date']=='2023-03-30']
print('\n2023-03-30 rows', len(d))
print(d[['event_id','line','over_decimal','under_decimal','mean_count_model','p_over','q_over_conditional','p_push']].head(12).to_string())
print('unique p_over on that date:', d['p_over'].nunique())
# check p_over vs q_over_conditional relation
print('\np_push stats:', s['p_push'].describe().to_dict())
print('q_over_conditional - p_over mean:', (s['q_over_conditional']-s['p_over']).mean())
# is p_over consistent with NB(mu=mean_count_model, alpha?) vs line?
fm = json.loads((R/'staging/mlb_pipeline/out/frozen_model.json').read_text(encoding='utf-8-sig'))
fam = fm['families']['fg_open'] if 'families' in fm else fm
print('\nfrozen fg_open keys:', list(fam.keys()))
cm = fam.get('count_model', {})
print('count_model params:', cm.get('parameters'))
print('dispersion:', cm.get('dispersion'), cm.get('alpha'))
# recompute P(over) for first rows using declared mu and dispersion
par = np.array(cm.get('parameters', []))
print('len params', len(par))
alpha = None
for k,v in cm.items():
    if 'disp' in k.lower() or 'alpha' in k.lower(): print('alpha field', k, v); alpha=float(v)
if alpha is None and len(par)>0: alpha = np.exp(par[-1]); print('assumed alpha=exp(last)=', alpha)
mu = s['mean_count_model'].values[:5]; line=s['line'].values[:5]
r = 1/alpha
p = r/(r+mu)
calc = nbinom.sf(np.floor(line), r, p)
print('recomputed P(over) first 5 with mu=mean_count_model:', np.round(calc,4))
print('actual p_over first 5:', np.round(s['p_over'].values[:5],4))
