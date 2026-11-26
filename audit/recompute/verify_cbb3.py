import pandas as pd, numpy as np
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
CBB = R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z'

def boot(vals, clusters, nboot=4000, seed=11):
    rng=np.random.default_rng(seed); u,inv=np.unique(np.asarray(clusters),return_inverse=True)
    cnt=np.bincount(inv,minlength=len(u)).astype(float); s=np.bincount(inv,weights=np.asarray(vals,float),minlength=len(u))
    n=len(u); out=np.empty(nboot)
    for b in range(nboot):
        p=rng.integers(0,n,n); c=cnt[p].sum(); out[b]=s[p].sum()/c
    return np.percentile(out,[2.5,97.5]), out

b = pd.read_csv(CBB/'backtest_bets.csv', low_memory=False)
for c in ('profit','line','actual_total','decimal'):
    b[c]=pd.to_numeric(b[c],errors='coerce')
b['date']=pd.to_datetime(b['date']); b['bad']=b['line']>100
def stats(x):
    nz=x[x['profit']!=0]
    ci,rng=boot(x['profit'].fillna(0).values, x['date'].dt.strftime('%Y-%m-%d').values)
    return len(x), len(nz), (nz['profit']>0).mean(), x['profit'].mean(), ci, float(np.mean(rng<=0))
for label,x in [('ALL',b),('line<=100',b[~b['bad']]),('line<=90',b[b['line']<=90]),('line<=85',b[b['line']<=85]),('line<=80',b[b['line']<=80])]:
    n,nnz,h,r,ci,p = stats(x)
    print('%-10s n=%3d nonpush=%3d hit=%.4f ROI=%+.4f%% ci=[%+.2f%%,%+.2f%%] p(ROI<=0)=%.3f mean_dec=%.4f SE=%.2fpp' % (
        label,n,nnz,h,100*r,100*ci[0],100*ci[1],p,x['decimal'].mean(),100*x['profit'].std(ddof=1)/np.sqrt(n)))
print()
for s in sorted(b['season'].unique()):
    a=b[b['season']==s]
    for thr in (100,80):
        c=a[a['line']<=thr]
        nz=c[c['profit']!=0]
        print('season %-6s line<=%-3d n=%3d hit=%.4f ROI=%+.4f%%' % (s,thr,len(c),(nz['profit']>0).mean(),100*c['profit'].mean()))
    print()
# source verification
src = R/'Game Results/output/ncaab_totals.csv'
s = pd.read_csv(src, low_memory=False, usecols=['event_id','date_et','period','period_label','book','open_total','close_total'])
s['date_et']=pd.to_datetime(s['date_et'],errors='coerce')
print('source periods:', s['period'].value_counts().to_dict())
for ev in (3933838, 3933862, 3756655):
    sub = s[s['event_id']==ev]
    print('\nevent', ev, 'rows', len(sub))
    if len(sub):
        sub = sub.copy(); sub['date']=sub['date_et'].dt.date
        print(sub.drop(columns=['date_et']).to_string(index=False))
# prevalence in source
h1 = s[s['period'].astype(str).str.lower().isin(['1st_half','first_half','h1'])]
print('\nsource 1st-half rows:', len(h1), '| open_total>100:', int((h1['open_total']>100).sum()), '| close_total>100:', int((h1['close_total']>100).sum()))
print('source full-game rows:', int((s['period'].astype(str).str.lower().str.contains('full|game')).sum()) if 'period' in s else 'n/a')
