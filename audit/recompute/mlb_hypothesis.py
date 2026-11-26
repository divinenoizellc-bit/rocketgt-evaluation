import pandas as pd, numpy as np
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
m = pd.read_csv(R/'staging/mlb_pipeline/out/backtest_predictions.csv', low_memory=False)
io = 1/m['over_decimal']; iu = 1/m['under_decimal']
q = io/(io+iu)
m['q_mkt']=q
for fam, s in m.groupby('family'):
    g = s.groupby(['over_decimal','under_decimal'])['p_over'].nunique()
    print('MLB', fam, 'groups by price-pair:', len(g), '| max unique p_over within price-pair:', g.max(),
          '| mean unique', round(g.mean(),2))
    # regression p_over ~ q_mkt
    x = s['q_mkt'].values; y = s['p_over'].values
    A = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A@coef
    print('   p_over = %.4f + %.4f*q_mkt | resid sd=%.5f | R2=%.5f' % (coef[0], coef[1], res.std(), 1-res.var()/y.var()))
    # with line and mean
    A2 = np.column_stack([np.ones(len(x)), x, s['line'].values, s['mean_count_model'].values])
    coef2, *_ = np.linalg.lstsq(A2, y, rcond=None)
    res2 = y - A2@coef2
    print('   +line+mean: coefs', np.round(coef2,4), '| resid sd=%.5f' % res2.std())
    print('   p_over - q_mkt: mean %+.5f sd %.5f' % ((y-x).mean(), (y-x).std()))
# same check on NHL for contrast
n = pd.read_csv(R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv', low_memory=False)
io=1/n['over_decimal']; iu=1/n['under_decimal']; n['q_mkt']=io/(io+iu)
for fam, s in n.groupby('family'):
    x=s['q_mkt'].values; y=s['p_over'].values
    A=np.column_stack([np.ones(len(x)),x]); coef,*_=np.linalg.lstsq(A,y,rcond=None); res=y-A@coef
    A2=np.column_stack([np.ones(len(x)),x,s['line'].values,s['mean_count_model'].values])
    coef2,*_=np.linalg.lstsq(A2,y,rcond=None); res2=y-A2@coef2
    print('NHL %-9s p_over=%.4f+%.4f*q | resid sd %.5f | +line+mean resid sd %.5f' % (fam, coef[0],coef[1], res.std(), res2.std()))
    break
