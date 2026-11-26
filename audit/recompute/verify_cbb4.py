import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
CBB = R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z'
# --- CBB 509 subset: book fair, hit, CLV ---
d = pd.read_csv(CBB/'backtest_predictions.csv', low_memory=False)
d['qual']=d['qualified'].astype(str).str.lower().isin(['true','1'])
d['side']=d['side'].astype(str).str.lower()
for c in ('line','actual_total','over_decimal','under_decimal','decimal','profit','p_win_conditional','p_win','point_ev','conservative_ev'):
    d[c]=pd.to_numeric(d[c],errors='coerce')
d['date']=pd.to_datetime(d['date'])
b=d[d['qual']].copy()
io=1/b['over_decimal']; iu=1/b['under_decimal']; b['q_side']=np.where(b['side']=='over',io/(io+iu),iu/(io+iu))
for lab,x in [('all',b),('line<=100',b[b['line']<=100]),('line<=80',b[b['line']<=80])]:
    nz=x[x['profit']!=0]
    print('%-10s n=%d hit=%.4f q_book=%.4f model=%.4f edge=%.2fpp real_edge=%.2fpp ROI=%.4f%%' % (
        lab,len(x),(nz['profit']>0).mean(), nz['q_side'].mean(), nz['p_win_conditional'].mean(),
        100*(nz['p_win_conditional'].mean()-nz['q_side'].mean()), 100*((nz['profit']>0).mean()-nz['q_side'].mean()), 100*x['profit'].mean()))
# CLV for line<=100
keep=b[b['line']<=100]
close=d[d['family']=='h1_close'][['event_id','period','over_decimal','under_decimal']]
m=keep.merge(close,on=['event_id','period'],suffixes=('','_c')).drop_duplicates(['event_id','period'])
dc=np.where(m['side']=='over',m['over_decimal_c'],m['under_decimal_c'])
clv=m['decimal'].values/dc-1
t=clv.mean()/(clv.std(ddof=1)/np.sqrt(len(clv)))
print('CLV line<=100: n=%d mean=%+.3f%% t=%.2f' % (len(clv),100*clv.mean(),t))
# how many of the 41 artifact bets had extreme claimed EV
art=b[b['line']>100]
print('artifact bets: n=%d mean point_ev=%.3f cons_ev=%.3f min_line=%.0f max_line=%.0f' % (
    len(art), art['point_ev'].mean(), art['conservative_ev'].mean(), art['line'].min(), art['line'].max()))
# --- global plausibility scan ---
runs={'MLB':'staging/mlb_pipeline/out/backtest_predictions.csv','NHL':'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
      'NFL':'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv','CFB':'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv'}
print('\n=== global period-line plausibility (line outside [0.35x, 2.5x] of period actual median) ===')
for sp,rel in runs.items():
    x=pd.read_csv(R/rel, low_memory=False)
    x['line']=pd.to_numeric(x['line'],errors='coerce'); x['actual_total']=pd.to_numeric(x['actual_total'],errors='coerce')
    x['qual']=x['qualified'].astype(str).str.lower().isin(['true','1'])
    for per,s in x.groupby('period'):
        med=s['actual_total'].median()
        bad=s[(s['line']<0.35*med)|(s['line']>2.5*med)]
        print('%-4s %-3s n=%-6d actual_p50=%.1f line[min,max]=[%.1f,%.1f] implausible=%d qualified=%d' % (
            sp,per,len(s),med,s['line'].min(),s['line'].max(),len(bad),int(bad['qual'].sum())))
# CBB fg low lines
c=pd.read_csv(R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv', low_memory=False)
c['line']=pd.to_numeric(c['line'],errors='coerce'); c['period']=c['period'].astype(str)
for per,s in c.groupby('period'):
    med=s['actual_total'].median(); bad=s[(s['line']<0.35*med)|(s['line']>2.5*med)]
    print('CBB  %-3s n=%-6d actual_p50=%.1f line[min,max]=[%.1f,%.1f] implausible=%d qualified=%d' % (per,len(s),med,s['line'].min(),s['line'].max(),len(bad),int(bad['qualified'].astype(str).str.lower().isin(['true','1']).sum())))
# pooled corrected
old_bets, old_profit = 7195, -193.44
cbb_all_profit = 550*0.06417945690672967
cbb_fix_profit = 509*(-0.0038779)
print('\npooled: old %.2f units/%d bets ROI=%.3f%% | corrected %.2f units/%d bets ROI=%.3f%%' % (
    old_profit, old_bets, 100*old_profit/old_bets,
    old_profit - cbb_all_profit + cbb_fix_profit, old_bets-41,
    100*(old_profit - cbb_all_profit + cbb_fix_profit)/(old_bets-41)))
