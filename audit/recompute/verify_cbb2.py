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
for c in ('profit','line','actual_total','decimal','p_win','conservative_ev'):
    b[c]=pd.to_numeric(b[c],errors='coerce')
b['date']=pd.to_datetime(b['date']); b['bad']=b['line']>100
print('CBB bets: all n=%d ROI=%.6f hit=%.4f' % (len(b), b['profit'].mean(), (b['profit']>0).mean()))
print('  line>100: n=%d wins=%d ROI=%.4f meanline=%.1f meanactual=%.1f' % (b['bad'].sum(), (b.loc[b['bad'],'profit']>0).sum(), b.loc[b['bad'],'profit'].mean(), b.loc[b['bad'],'line'].mean(), b.loc[b['bad'],'actual_total'].mean()))
print('  line<=100: n=%d ROI=%.6f hit=%.4f maxline=%.1f' % ((~b['bad']).sum(), b.loc[~b['bad'],'profit'].mean(), (b.loc[~b['bad'],'profit']>0).mean(), b.loc[~b['bad'],'line'].max()))
for thr in (100,90,85,80,75,70):
    x=b[b['line']<=thr]; ci,rng=boot(x['profit'].fillna(0).values, x['date'].dt.strftime('%Y-%m-%d').values)
    print('  line<=%-3d n=%-4d ROI=%+.4f%% ci=[%.2f%%,%.2f%%] p(ROI<=0)=%.3f hit=%.4f' % (thr,len(x),100*x['profit'].mean(),100*ci[0],100*ci[1],float(np.mean(rng<=0)),(x['profit']>0).mean()))
ci,rng=boot(b['profit'].fillna(0).values, b['date'].dt.strftime('%Y-%m-%d').values)
print('  ALL      n=%d ROI=%.4f%% ci=[%.2f%%,%.2f%%] p(ROI<=0)=%.4f' % (len(b),100*b['profit'].mean(),100*ci[0],100*ci[1],float(np.mean(rng<=0))))
print('\nper-season:')
for s in sorted(b['season'].unique()):
    a=b[b['season']==s]; c=a[a['line']<=100]
    print('  %-6s all n=%-4d ROI=%+.4f%% | excl-artifact n=%-4d ROI=%+.4f%% (W/L %d/%d)' % (
        s,len(a),100*a['profit'].mean(),len(c),100*c['profit'].mean(),int((c['profit']>0).sum()),int((c['profit']<0).sum())))

# source verification
src = R/'Game Results/output/ncaab_totals.csv'
print('\nsource exists:', src.exists())
if src.exists():
    hdr = pd.read_csv(src, nrows=0); print('source cols:', list(hdr.columns)[:25])
    use = [c for c in hdr.columns if c.lower() in ('event_id','date','period','open_total','close_total','actual_total','total','sport')]
    print('using', use)
    s = pd.read_csv(src, low_memory=False, usecols=use)
    s['date']=pd.to_datetime(s['date'],errors='coerce')
    for ev in (3933838, 3933862, 3756655):
        sub = s[s['event_id']==ev]
        if len(sub): print('event', ev); print(sub.to_string())
        else: print('event', ev, 'not found in source (sample may be under different id)')
    # how many half rows have open_total > 100
    if 'period' in s.columns:
        print('source period values:', s['period'].value_counts().to_dict())
