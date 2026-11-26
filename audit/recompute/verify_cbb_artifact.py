"""Verify the CBB impossible-line artifact and scan all sports for period-line plausibility."""
import pandas as pd, numpy as np, json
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

print('='*100); print('1) quotes.csv h1 line distribution')
q = pd.read_csv(CBB/'quotes.csv', low_memory=False)
q['line']=pd.to_numeric(q['line'],errors='coerce')
for per, s in q.groupby('period'):
    print(' period %-3s n=%-6d line min=%.1f p50=%.1f p99=%.1f max=%.1f | >100: %d | >90: %d' % (
        per, len(s), s['line'].min(), s['line'].median(), s['line'].quantile(.99), s['line'].max(),
        int((s['line']>100).sum()), int((s['line']>90).sum())))
h1 = q[(q['period']=='h1')]
bad = h1[h1['line']>100]
print(' h1 rows line>100:', len(bad), '| eligible:', int(bad['quote_eligible'].astype(str).str.lower().isin(['true','1']).sum()),
      '| selected:', int(bad['model_quote_selected'].astype(str).str.lower().isin(['true','1']).sum()))
print(' by quote_kind:', bad['quote_kind'].value_counts().to_dict(), '| books:', bad['book'].value_counts().to_dict())
# which games
print(' distinct events:', bad['event_id'].nunique(), '| date range', bad['date'].min(), bad['date'].max())
print(' sample rows:'); print(bad[['event_id','date','period','book','quote_kind','line','over_american','under_american','quote_eligible','model_quote_selected']].head(8).to_string())

print(); print('='*100); print('2) features.csv (model window) line distribution by split season')
f = pd.read_csv(CBB/'features.csv', low_memory=False, usecols=['event_id','season','period','line','quote_kind','model_quote_selected','actual_total'])
for per, s in f.groupby('period'):
    print(' period %-3s n=%-6d max line %.1f | >100: %d | >90: %d' % (per, len(s), s['line'].max(), int((s['line']>100).sum()), int((s['line']>90).sum())))
fh = f[(f['period']=='h1')]
print(' h1 features rows line>100 by season:', fh[fh['line']>100].groupby('season').size().to_dict())
print(' h1 features rows line>100 by quote_kind:', fh[fh['line']>100]['quote_kind'].value_counts().to_dict())

print(); print('='*100); print('3) bets.csv artifact')
b = pd.read_csv(CBB/'backtest_bets.csv', low_memory=False)
b['profit']=pd.to_numeric(b['profit'],errors='coerce'); b['line']=pd.to_numeric(b['line'],errors='coerce')
b['actual_total']=pd.to_numeric(b['actual_total'],errors='coerce'); b['date']=pd.to_datetime(b['date'])
b['bad']=b['line']>100
print(' bets', len(b), '| line>100:', int(b['bad'].sum()), '| W/L for bad:', int((b.loc[b['bad'],'profit']>0).sum()), '/', int((b.loc[b['bad'],'profit']<0).sum()))
print(' bad bets ROI %.4f | mean line %.1f | mean actual %.1f | mean decimal %.4f' % (
    b.loc[b['bad'],'profit'].mean(), b.loc[b['bad'],'line'].mean(), b.loc[b['bad'],'actual_total'].mean(), b.loc[b['bad'],'decimal'].mean()))
print(' bad bets seasons:', b.loc[b['bad'],'season'].value_counts().to_dict())
print(' good bets: n=%d ROI=%.6f hit=%.4f' % (len(b[~b['bad']]), b.loc[~b['bad'],'profit'].mean(), (b.loc[~b['bad'],'profit']>0).mean()))
for thr in (100,90,80,70):
    x=b[b['line']<=thr]
    lo,hi,_=boot(x['profit'].fillna(0).values, x['date'].dt.strftime('%Y-%m-%d').values)
    rng=boot(x['profit'].fillna(0).values, x['date'].dt.strftime('%Y-%m-%d').values)[1]
    print(' line<=%-3d n=%-4d ROI=%+.4f%% ci=[%.2f%%,%.2f%%] p(ROI<=0)=%.3f hit=%.4f' % (
        thr, len(x), 100*x['profit'].mean(), 100*lo, 100*hi, float(np.mean(rng<=0)), (x['profit']>0).mean()))
# original
lo,hi,rng = boot(b['profit'].fillna(0).values, b['date'].dt.strftime('%Y-%m-%d').values)
print(' ALL      n=%d ROI=%.4f%% ci=[%.2f%%,%.2f%%] p(ROI<=0)=%.4f' % (len(b), 100*b['profit'].mean(),100*lo,100*hi, float(np.mean(rng<=0))))
# per season
print('\n per-season ROI (all vs line<=100):')
for s in sorted(b['season'].unique()):
    a=b[b['season']==s]; c=a[a['line']<=100]
    print('  season %-6s all n=%-4d ROI=%+.4f%% | excl n=%-4d ROI=%+.4f%%' % (s, len(a), 100*a['profit'].mean(), len(c), 100*c['profit'].mean() if len(c) else np.nan))

print(); print('='*100); print('4) global period-line plausibility scan')
runs = {'NHL':'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
        'NFL':'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv',
        'CBB':'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv',
        'CFB':'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv',
        'MLB':'staging/mlb_pipeline/out/backtest_predictions.csv'}
for sp, rel in runs.items():
    d=pd.read_csv(R/rel, low_memory=False)
    d['line']=pd.to_numeric(d['line'],errors='coerce'); d['actual_total']=pd.to_numeric(d['actual_total'],errors='coerce')
    d['qual']=d['qualified'].astype(str).str.lower().isin(['true','1'])
    print('--', sp)
    for per, s in d.groupby('period'):
        med = s['actual_total'].median()
        implaus = s[s['line']>3*med] if med>0 else s.iloc[0:0]
        print('   %-3s n=%-6d line[min,p50,max]=[%.1f,%.1f,%.1f] actual_p50=%.1f | line>3x_actual_median: %d | qualified among them: %d' % (
            per, len(s), s['line'].min(), s['line'].median(), s['line'].max(), med, len(implaus), int(implaus['qual'].sum())))
