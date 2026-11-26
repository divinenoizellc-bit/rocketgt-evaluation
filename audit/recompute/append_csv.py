"""Append the CBB artifact-excluded cohorts to backtest_metrics.csv so the CSV matches the report."""
import pandas as pd, numpy as np
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = R/'audit/recompute'
df = pd.read_csv(OUT/'backtest_metrics.csv')
CBB = R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z'
d = pd.read_csv(CBB/'backtest_predictions.csv', low_memory=False)
d['qual']=d['qualified'].astype(str).str.lower().isin(['true','1'])
d['side']=d['side'].astype(str).str.lower()
for c in ('line','actual_total','over_decimal','under_decimal','decimal','profit','p_win_conditional','p_win','point_ev','conservative_ev'):
    d[c]=pd.to_numeric(d[c],errors='coerce')
d['date']=pd.to_datetime(d['date'])
b=d[d['qual']].copy()
io=1/b['over_decimal']; iu=1/b['under_decimal']; b['q_side']=np.where(b['side']=='over',io/(io+iu),iu/(io+iu))
emap={'38103':'source38103','38305':'source38305','44306':'source44306+64621','64621':'source44306+64621'}

def boot(vals, clusters, nboot=4000, seed=11):
    rng=np.random.default_rng(seed); u,inv=np.unique(np.asarray(clusters),return_inverse=True)
    cnt=np.bincount(inv,minlength=len(u)).astype(float); s=np.bincount(inv,weights=np.asarray(vals,float),minlength=len(u))
    n=len(u); out=np.empty(nboot)
    for i in range(nboot):
        p=rng.integers(0,n,n); c=cnt[p].sum(); out[i]=s[p].sum()/c
    return out

from scipy import stats
rows=[]
for label, thr in (('CBB_h1_open_plausible_le100',100),('CBB_h1_open_le80',80)):
    x=b[b['line']<=thr].copy()
    nz=x[x['profit']!=0]
    v=x['profit'].fillna(0).values
    draws=boot(v, x['date'].dt.strftime('%Y-%m-%d').values)
    se=float(np.std(draws,ddof=1)); iid=float(np.std(v,ddof=1)/np.sqrt(len(v)))
    t=float(v.mean()/se)
    ep={k:dict(bets=int(len(g)),roi=float(g['profit'].fillna(0).mean())) for k,g in x.assign(ep=x['season'].astype(str).map(emap)).dropna(subset=['ep']).groupby('ep')}
    rows.append(dict(sport='CBB', family=label, period='h1', quote_kind='open', n_bets=len(x), n_nonpush=len(nz),
        wins=int((x['profit']>0).sum()), losses=int((x['profit']<0).sum()), pushes=int((x['profit']==0).sum()),
        hit_rate=float((nz['profit']>0).mean()), roi=float(v.mean()), profit_units=float(v.sum()),
        mean_decimal=float(x['decimal'].mean()), day_ci_lo=float(np.percentile(draws,2.5)), day_ci_hi=float(np.percentile(draws,97.5)),
        day_cluster_se=se, iid_se=iid, se_inflation=se/iid, t_day_cluster=t,
        p_one_sided_day_cluster=float(stats.t.sf(t, max(2,x['date'].nunique()-1))),
        mean_p_win_cond=float(nz['p_win_conditional'].mean()), mean_p_win_incl=float(x['p_win'].mean()),
        mean_q_book_side=float(nz['q_side'].mean()), mean_edge_pp=float(100*(nz['p_win_conditional'].mean()-nz['q_side'].mean())),
        hit_minus_book_pp=float(100*((nz['profit']>0).mean()-nz['q_side'].mean())),
        mean_point_ev=float(x['point_ev'].mean()), mean_cons_ev=float(x['conservative_ev'].mean()),
        roi_minus_point_ev_pp=float(100*(v.mean()-x['point_ev'].mean())), roi_minus_cons_ev_pp=float(100*(v.mean()-x['conservative_ev'].mean())),
        noedge_expected_roi=float(np.mean(nz['q_side']*nz['decimal'].values-1)),
        brier_model=float(np.mean((nz['p_win_conditional']-(nz['profit']>0))**2)),
        brier_book=float(np.mean((nz['q_side']-(nz['profit']>0))**2)),
        brier_delta_sel=float(np.mean((nz['p_win_conditional']-(nz['profit']>0))**2)-np.mean((nz['q_side']-(nz['profit']>0))**2)),
        days=int(x['date'].nunique()), mean_hold_pct=float(100*np.mean(1/x['over_decimal']+1/x['under_decimal']-1)),
        epochs=str(ep)))
df2 = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
df2.to_csv(OUT/'backtest_metrics.csv', index=False, float_format='%.6g')
print('metrics rows now', len(df2))
print(df2.tail(2)[['sport','family','n_bets','hit_rate','roi','day_ci_lo','day_ci_hi','p_one_sided_day_cluster','epochs']].to_string())
