"""Recompute v2: correct calibration definitions, book-benchmark skill test, CLV, power.

Model forecast (as the pipeline defines it):
  all quotes : q_over_conditional  (P(over | nonpush))
  selected   : p_win_conditional
Book benchmark: q_norm = (1/o)/((1/o)+(1/u))  (pushes excluded rows only)
"""
import pandas as pd, numpy as np, json
from pathlib import Path
from scipy import stats

R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = R/'audit/recompute'
NBOOT = 4000
RUNS = {
 'MLB': (R/'staging/mlb_pipeline/out/backtest_predictions.csv', R/'staging/mlb_pipeline/out/backtest_report.json'),
 'NHL': (R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv', R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_report.json'),
 'NFL': (R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv', R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_report.json'),
 'CBB': (R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv', R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_report.json'),
 'CFB': (R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv', R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_report.json'),
}

def boot_mean(vals, clusters, nboot=NBOOT, seed=11):
    rng = np.random.default_rng(seed)
    u, inv = np.unique(np.asarray(clusters), return_inverse=True)
    cnt = np.bincount(inv, minlength=len(u)).astype(float)
    s = np.bincount(inv, weights=np.asarray(vals, float), minlength=len(u))
    n = len(u); out = np.empty(nboot)
    for b in range(nboot):
        p = rng.integers(0, n, n); c = cnt[p].sum(); out[b] = s[p].sum()/c
    return out

def dm_test(err_model, err_book, clusters):
    """Diebold-Mariano on squared-error differential, day-clustered SE."""
    d = np.asarray(err_model)-np.asarray(err_book)
    cl = np.asarray(clusters)
    n = len(d)
    se_iid = d.std(ddof=1)/np.sqrt(n)
    g = pd.DataFrame({'d': d, 'c': cl}).groupby('c')['d'].agg(['sum','size'])
    k = len(g)
    # cluster-robust SE of the mean
    gs = g['sum'].values; gn = g['size'].values
    se_cl = np.sqrt((k/(k-1))*np.sum((gs - d.mean()*gn)**2)/n**2)
    t = d.mean()/se_cl if se_cl > 0 else np.nan
    return dict(n=n, brier_model=float(np.mean(np.asarray(err_model)**2)) if False else None,
                mean_diff=float(d.mean()), se_iid=float(se_iid), se_day_cluster=float(se_cl),
                t_day_cluster=float(t), p_two_sided=float(2*stats.t.sf(abs(t), k-1)), clusters=int(k))

rows, checks = [], {}
for sport, (pp, rp) in RUNS.items():
    df = pd.read_csv(pp, low_memory=False)
    rep = json.loads(rp.read_text(encoding='utf-8-sig'))
    df['qual'] = df['qualified'].astype(str).str.lower().isin(['true','1'])
    df['side'] = df['side'].astype(str).str.lower()
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    for c in ('over_decimal','under_decimal','line','actual_total','p_over','p_under','p_push',
              'p_win','p_win_conditional','point_ev','conservative_ev','profit','q_over_conditional'):
        df[c] = pd.to_numeric(df.get(c), errors='coerce')
    io = 1/df['over_decimal']; iu = 1/df['under_decimal']
    df['q_over'] = io/(io+iu)
    df['q_under'] = iu/(io+iu)
    df['push'] = df['actual_total'] == df['line']
    emap = {str(s): k for k, v in (rep.get('protocol',{}).get('epochs') or {}).items() for s in v}
    schk = dict(sport=sport,
                families={k: int(v) for k, v in df['family'].value_counts().items()},
                qualified_by_family={k: int(v) for k, v in df.loc[df['qual'],'family'].value_counts().items()},
                qualified_by_side={k: int(v) for k, v in df.loc[df['qual'],'side'].value_counts().items()},
                frozen_weights={fn: rep['markets'].get(fn,{}).get('development_choice',{}).get('selected') for fn in []},
                )
    # ---- all-quote skill vs book ----
    allq = {}
    for fam, s in df.groupby('family'):
        nz = s[~s['push'] & s['q_over'].notna() & s['q_over_conditional'].notna()]
        if len(nz) < 30: continue
        y = (nz['actual_total'] > nz['line']).astype(float).values
        pm = nz['q_over_conditional'].values; pb = nz['q_over'].values
        dm = dm_test((pm-y)**2, (pb-y)**2, nz['date'].dt.strftime('%Y-%m-%d').values)
        allq[fam] = dict(n=int(len(nz)), mean_p_model=float(pm.mean()), mean_p_book=float(pb.mean()),
                         hit_over=float(y.mean()), gap_pp=float(100*(pm.mean()-y.mean())),
                         brier_model=float(np.mean((pm-y)**2)), brier_book=float(np.mean((pb-y)**2)),
                         brier_delta=float(np.mean((pm-y)**2)-np.mean((pb-y)**2)),
                         dm_t=dm['t_day_cluster'], dm_p=dm['p_two_sided'], clusters=dm['clusters'])
    schk['all_quote_skill'] = allq
    for fam, s in df.groupby('family'):
        b = s[s['qual']].copy()
        if len(b) == 0:
            continue
        nz = b[~b['push']].copy()
        y = (nz['profit'] > 0).astype(float).values
        p = nz['p_win_conditional'].values
        qside = np.where(nz['side']=='over', nz['q_over'], nz['q_under']).astype(float)
        cl = nz['date'].dt.strftime('%Y-%m-%d').values
        dm = dm_test((p-y)**2, (qside-y)**2, cl)
        # CLV: close quote for the same event/period
        close = df[(df['family'] == fam.replace('_open','_close')) & (df['event_id'].isin(b['event_id']))].copy()
        clv_n = 0; clv_pct = None; clv_pos = None; qclose = None; lineclose = None
        if len(close):
            m = b.merge(close[['event_id','period','over_decimal','under_decimal','line']], on=['event_id','period'], suffixes=('','_c'))
            m = m.drop_duplicates(['event_id','period'])
            if len(m):
                d_close = np.where(m['side']=='over', m['over_decimal_c'], m['under_decimal_c'])
                v = m['decimal'].values/d_close - 1
                io2 = 1/m['over_decimal_c']; iu2 = 1/m['under_decimal_c']; qoc = io2/(io2+iu2)
                qsc = np.where(m['side']=='over', qoc, 1-qoc)
                clv_n = int(len(m)); clv_pct = float(np.nanmean(v)*100); clv_pos = float(np.nanmean(v>0))
                qclose = float(np.nanmean(qsc)); lineclose = float(np.nanmean(m['line_c']-m['line']))
        prof = b['profit'].fillna(0).values
        draws = boot_mean(prof, b['date'].dt.strftime('%Y-%m-%d').values)
        se_cl = float(np.std(draws, ddof=1))
        iid_se = float(np.std(prof, ddof=1)/np.sqrt(len(prof)))
        t_cl = float(np.mean(prof)/se_cl) if se_cl else np.nan
        rec = dict(sport=sport, family=fam, period=b['period'].iloc[0], quote_kind=b['quote_kind'].iloc[0],
                   n_bets=int(len(b)), n_nonpush=int(len(nz)), wins=int((b['profit']>0).sum()),
                   losses=int((b['profit']<0).sum()), pushes=int((b['profit']==0).sum()),
                   hit_rate=float(y.mean()), roi=float(np.mean(prof)), profit_units=float(np.sum(prof)),
                   mean_decimal=float(b['decimal'].mean()),
                   day_ci_lo=float(np.percentile(draws,2.5)), day_ci_hi=float(np.percentile(draws,97.5)),
                   day_cluster_se=se_cl, iid_se=iid_se, se_inflation=se_cl/iid_se,
                   t_day_cluster=t_cl, p_one_sided_day_cluster=float(stats.t.sf(t_cl, max(2,b['date'].nunique()-1))) if np.isfinite(t_cl) else None,
                   mean_p_win_cond=float(p.mean()), mean_p_win_incl=float(b['p_win'].mean()),
                   mean_q_book_side=float(qside.mean()), mean_edge_pp=float(100*(p.mean()-qside.mean())),
                   hit_minus_book_pp=float(100*(y.mean()-qside.mean())),
                   mean_point_ev=float(b['point_ev'].mean()), mean_cons_ev=float(b['conservative_ev'].mean()),
                   roi_minus_point_ev_pp=float(100*(np.mean(prof)-b['point_ev'].mean())),
                   roi_minus_cons_ev_pp=float(100*(np.mean(prof)-b['conservative_ev'].mean())),
                   noedge_expected_roi=float(np.mean(qside*nz['decimal'].values-1)),
                   brier_model=float(np.mean((p-y)**2)), brier_book=float(np.nanmean((qside-y)**2)),
                   brier_delta_sel=float(np.mean((p-y)**2)-np.nanmean((qside-y)**2)),
                   dm_t_sel=dm['t_day_cluster'], dm_p_sel=dm['p_two_sided'],
                   clv_n=clv_n, clv_mean_pct=clv_pct, clv_pos_share=clv_pos,
                   close_q_side=qclose, line_move_toward_side=lineclose,
                   days=int(b['date'].nunique()), mean_hold_pct=float(100*np.mean(io+iu-1)))
        rec['epochs'] = json.dumps({k: dict(bets=int(len(v)), roi=float(v['profit'].fillna(0).mean()))
                                    for k, v in b.assign(ep=b['season'].astype(str).map(emap)).dropna(subset=['ep']).groupby('ep')}, default=float)
        rows.append(rec)
    checks[sport] = schk

met = pd.DataFrame(rows)
met.to_csv(OUT/'backtest_metrics.csv', index=False, float_format='%.6g')
(OUT/'backtest_skill.json').write_text(json.dumps(checks, indent=1, default=float), encoding='utf-8')
pd.set_option('display.width', 320); pd.set_option('display.max_columns', 80)
print(met[['sport','family','n_bets','n_nonpush','hit_rate','roi','day_ci_lo','day_ci_hi','t_day_cluster',
           'mean_p_win_cond','mean_q_book_side','mean_edge_pp','hit_minus_book_pp','mean_point_ev','mean_cons_ev',
           'noedge_expected_roi','brier_delta_sel','dm_t_sel','clv_n','clv_mean_pct']].to_string())
print()
for sp, v in checks.items():
    print('==', sp, 'all-quote skill (model vs de-vig book):')
    for f, d in v['all_quote_skill'].items():
        print('  %-9s n=%-6d gap=%+.2fpp brierM=%.5f brierB=%.5f delta=%+.5f DMt=%+.2f p=%.3f' % (
            f, d['n'], d['gap_pp'], d['brier_model'], d['brier_book'], d['brier_delta'], d['dm_t'], d['dm_p']))
