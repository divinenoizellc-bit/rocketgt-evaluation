"""Independent recomputation of all backtest metrics for Sports RocketGT audit.

Reads prediction-level CSVs (read-only), recomputes:
  - n rows/events/bets, hit rate (excl. pushes), ROI, mean decimal
  - day-clustered bootstrap 95% CI (4000 resamples) + game-clustered CI + iid t p-value
  - per-epoch ROI using the epoch map declared in each report
  - calibration gap (mean p vs hit), bins, Brier model vs de-vigged book baseline
  - MAE of model mean total vs line and vs actual
  - model-market edge (p_model - de-vigged book), vig paid, no-edge baseline
  - CLV for open bets vs close quote (same event/period/side)
Outputs: audit/recompute/backtest_metrics.csv, audit/recompute/backtest_checks.json
"""
import pandas as pd, numpy as np, json, sys
from pathlib import Path

R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = R/'audit/recompute'
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(20261111)
NBOOT = 4000

RUNS = {
 'MLB': dict(pred=R/'staging/mlb_pipeline/out/backtest_predictions.csv',
             rep=R/'staging/mlb_pipeline/out/backtest_report.json', dir=R/'staging/mlb_pipeline/out'),
 'NHL': dict(pred=R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
             rep=R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_report.json',
             dir=R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z'),
 'NFL': dict(pred=R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv',
             rep=R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_report.json',
             dir=R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z'),
 'CBB': dict(pred=R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv',
             rep=R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_report.json',
             dir=R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z'),
 'CFB': dict(pred=R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv',
             rep=R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_report.json',
             dir=R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z'),
}

def q(s):
    """coerce bool-ish column"""
    return s.astype(str).str.lower().isin(['true','1','1.0'])

def devig(o, u):
    o = pd.to_numeric(o, errors='coerce'); u = pd.to_numeric(u, errors='coerce')
    io = np.where(o > 1, 1.0/o, np.nan); iu = np.where(u > 1, 1.0/u, np.nan)
    tot = io + iu
    return io/tot, iu/tot, tot-1.0   # q_over, q_under, hold

def boot_ci(vals, clusters, nboot=NBOOT, rng=RNG):
    """cluster (block) bootstrap of the mean; resample clusters with replacement."""
    vals = np.asarray(vals, float); clusters = np.asarray(clusters)
    uniq, inv = np.unique(clusters, return_inverse=True)
    # sums/counts per cluster
    n = len(uniq)
    cnt = np.bincount(inv, minlength=n).astype(float)
    ssum = np.bincount(inv, weights=vals, minlength=n)
    if n < 2: return (np.nan, np.nan, np.nan)
    means = np.empty(nboot)
    for b in range(nboot):
        pick = rng.integers(0, n, n)
        c = cnt[pick].sum()
        means[b] = ssum[pick].sum()/c if c > 0 else np.nan
    lo, hi = np.nanpercentile(means, [2.5, 97.5])
    return (float(lo), float(hi), float(np.nanstd(means, ddof=1)))

def epoch_map(rep):
    p = rep.get('protocol', {})
    e = p.get('epochs') or {}
    return {str(s): name for name, seasons in e.items() for s in seasons}

def epoch_bounds_from_games(games_csv, emap):
    """date range of each epoch from games.csv"""
    if games_csv is None or not games_csv.exists(): return {}
    g = pd.read_csv(games_csv, usecols=['season','date'], low_memory=False)
    g['dt'] = pd.to_datetime(g['date'], errors='coerce')
    g['ep'] = g['season'].astype(str).map(emap)
    out = {}
    for ep, sub in g.dropna(subset=['ep']).groupby('ep'):
        out[ep] = dict(games=int(len(sub)), first=str(sub['dt'].min().date()), last=str(sub['dt'].max().date()))
    return out

rows = []
checks = {}

for sport, cfg in RUNS.items():
    rep = json.loads(cfg['rep'].read_text(encoding='utf-8-sig'))
    df = pd.read_csv(cfg['pred'], low_memory=False)
    df['qual'] = q(df['qualified'])
    df['side'] = df['side'].astype(str).str.lower()
    df['family'] = df['family'].astype(str)
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    for c in ('over_decimal','under_decimal','line','actual_total','p_over','p_under','p_push',
              'p_win','p_win_conditional','point_ev','conservative_ev','profit','mean_count_model',
              'q_over_conditional','decimal','point_ev_over','point_ev_under','conservative_ev_over','conservative_ev_under'):
        if c in df: df[c] = pd.to_numeric(df[c], errors='coerce')
    # ---- global accounting checks ----
    chk = dict(sport=sport, pred_rows=int(len(df)), pred_events=int(df['event_id'].nunique()),
               families={k:int(v) for k,v in df['family'].value_counts().items()},
               periods={k:int(v) for k,v in df['period'].value_counts().items()},
               quote_kinds={k:int(v) for k,v in df['quote_kind'].value_counts().items()},
               books={k:int(v) for k,v in df['book'].value_counts().items()},
               qualified_rows=int(df['qual'].sum()),
               qualified_by_family={k:int(v) for k,v in df.loc[df['qual'],'family'].value_counts().items()},
               qualified_by_side={k:int(v) for k,v in df.loc[df['qual'],'side'].value_counts().items()})
    # identity: p_over+p_under+p_push == 1
    ssum = df['p_over']+df['p_under']+df['p_push']
    chk['prob_sum_max_abs_err'] = float(np.nanmax(np.abs(ssum-1.0)))
    # p_win consistency vs p_side*(1-p_push)
    sidep = np.where(df['side']=='over', df['p_over'], np.where(df['side']=='under', df['p_under'], np.nan))
    pwin_pred = sidep*(1-df['p_push'])
    mask = df['qual']
    chk['pwin_vs_pside_max_abs_err'] = float(np.nanmax(np.abs(df.loc[mask,'p_win']-pwin_pred[mask]))) if mask.any() else None
    # profit accounting from actual_total vs line, independent of profit column
    if mask.any():
        b = df.loc[mask].copy()
        over = b['side']=='over'
        won = np.where(over, b['actual_total']>b['line'], b['actual_total']<b['line'])
        push = b['actual_total']==b['line']
        expect = np.where(push, 0.0, np.where(won, b['decimal']-1.0, -1.0))
        chk['profit_recompute_max_abs_diff'] = float(np.nanmax(np.abs(expect-b['profit'].fillna(0))))
        chk['profit_sign_mismatch'] = int(np.sum((np.sign(expect)!=np.sign(b['profit'].fillna(0)))))
        chk['push_rows_recomputed'] = int(push.sum())
        chk['push_rows_p_push_gt0'] = int(((b['p_push']>0)).sum())
        chk['bets_with_dec_lt_180'] = int((b['decimal']<1.80-1e-9).sum())
        chk['bets_with_PUSH_NOISE'] = int(((b['p_push']>0)&(~push)).sum())
    # ---- per-family cohort metrics ----
    emap = epoch_map(rep)
    if cfg.get('dir') and (cfg['dir']/'games.csv').exists():
        chk['epoch_date_bounds'] = epoch_bounds_from_games(cfg['dir']/'games.csv', emap)
    for fam, sub in df.groupby('family'):
        b = sub[sub['qual']].copy()
        rec = dict(sport=sport, family=fam, period=sub['period'].iloc[0] if len(sub) else None,
                   quote_kind=sub['quote_kind'].iloc[0] if len(sub) else None,
                   pred_rows=int(len(sub)), pred_events=int(sub['event_id'].nunique()),
                   n_bets=int(len(b)), n_events_bet=int(b['event_id'].nunique()))
        if len(b)==0:
            rec.update(hit_rate=None, roi=None, mean_decimal=None, day_ci_lo=None, day_ci_hi=None,
                       epoch_rois='', mean_p_win=None, calib_gap_pp=None)
        else:
            b['win'] = b['profit']>0; b['push'] = b['profit']==0
            nz = b[~b['push']]
            rec.update(
                n_nonpush=int(len(nz)),
                wins=int(b['win'].sum()), losses=int((b['profit']<0).sum()), pushes=int(b['push'].sum()),
                hit_rate=float(b['win'].sum()/len(nz)) if len(nz) else None,
                roi=float(b['profit'].fillna(0).mean()),
                profit_units=float(b['profit'].fillna(0).sum()),
                mean_decimal=float(b['decimal'].mean()),
                mean_p_win=float(b['p_win'].mean()),
                mean_p_push=float(b['p_push'].mean()),
                mean_point_ev=float(b['point_ev'].mean()),
                mean_conservative_ev=float(b['conservative_ev'].mean()),
                days=int(b['date'].nunique()),
            )
            # CIs
            lo_d, hi_d, se_d = boot_ci(b['profit'].fillna(0).values, b['date'].dt.strftime('%Y-%m-%d').values)
            lo_g, hi_g, se_g = boot_ci(b['profit'].fillna(0).values, b['event_id'].values)
            rec.update(day_ci_lo=lo_d, day_ci_hi=hi_d, day_cluster_se=se_d,
                       game_ci_lo=lo_g, game_ci_hi=hi_g, game_cluster_se=se_g)
            # iid t-test
            v = b['profit'].fillna(0).values
            se_iid = v.std(ddof=1)/np.sqrt(len(v)) if len(v)>1 else np.nan
            t = v.mean()/se_iid if se_iid and se_iid>0 else np.nan
            from scipy import stats
            rec.update(iid_se=float(se_iid), iid_t=float(t),
                       p_one_sided_iid=float(stats.t.sf(t, len(v)-1)) if np.isfinite(t) else None)
            # cluster-robust p: bootstrap distribution of mean centred at 0
            rng2 = np.random.default_rng(7)
            uniq, inv = np.unique(b['date'].dt.strftime('%Y-%m-%d').values, return_inverse=True)
            cnt = np.bincount(inv, minlength=len(uniq)).astype(float)
            ssum = np.bincount(inv, weights=v, minlength=len(uniq))
            draws = np.empty(NBOOT)
            n = len(uniq)
            for i in range(NBOOT):
                pick = rng2.integers(0, n, n)
                cc = cnt[pick].sum()
                draws[i] = ssum[pick].sum()/cc if cc else np.nan
            centred = draws - np.nanmean(draws)
            p_clus = float(np.mean(centred >= v.mean())) if v.mean()>0 else float(np.mean(centred <= v.mean()))
            rec.update(p_one_sided_day_cluster=min(1.0, max(p_clus, 1.0/NBOOT)))
            # epochs
            b['epoch'] = b['season'].astype(str).map(emap)
            ep = {}
            for name, esub in b.dropna(subset=['epoch']).groupby('epoch'):
                ep[name] = dict(bets=int(len(esub)), roi=float(esub['profit'].fillna(0).mean()),
                                wins=int((esub['profit']>0).sum()), losses=int((esub['profit']<0).sum()),
                                pushes=int((esub['profit']==0).sum()))
            rec['epoch_rois'] = json.dumps(ep, default=float)
            rec['epochs_declared'] = json.dumps(rep.get('protocol',{}).get('epochs',{}), default=str)
            # calibration on selected bets
            pv = b.loc[~b['push'],'p_win'].values; yv = b.loc[~b['push'],'win'].values.astype(float)
            rec['calib_gap_pp'] = float(100*(pv.mean()-yv.mean())) if len(pv) else None
            rec['brier_model_sel'] = float(np.mean((pv-yv)**2)) if len(pv) else None
            # de-vigged book prob for the bet side; edge
            _, q_under, hold = devig(b['over_decimal'], b['under_decimal'])
            q_over = 1-q_under
            q_side = np.where(b['side']=='over', q_over, q_under)
            npz = ~b['push'].values
            rec['mean_q_book_side'] = float(np.nanmean(q_side))
            rec['mean_edge_pp'] = float(100*np.nanmean(b['p_win'].values - q_side))
            rec['mean_hold_pct'] = float(100*np.nanmean(hold))
            rec['noedge_expected_roi'] = float(np.nanmean(q_side*b['decimal'].values - 1.0))
            rec['beats_book_hit'] = float(np.nanmean(q_side) - yv.mean())
            # brier vs book baseline (selected, nonpush only)
            rec['brier_book_sel'] = float(np.nanmean((q_side[npz]-yv)**2))
            # MAE model mean vs line / actual
            rec['mae_mean_vs_line'] = float(np.nanmean(np.abs(b['mean_count_model']-b['line'])))
            rec['mae_mean_vs_actual'] = float(np.nanmean(np.abs(b['mean_count_model']-b['actual_total'])))
            rec['bias_mean_vs_actual'] = float(np.nanmean(b['mean_count_model']-b['actual_total']))
            rec['mae_line_vs_actual'] = float(np.nanmean(np.abs(b['line']-b['actual_total'])))
            # CLV vs close quote (same event/period/side)
            close = sub
            cl = df[(df['family'].str.endswith('_close')) & (df['event_id'].isin(b['event_id']))].copy()
            cl = cl[cl['period'].isin(b['period'].unique())]
            if len(cl):
                m = b.merge(cl[['event_id','period','side','decimal','line']], on=['event_id','period','side'],
                           suffixes=('','_close'), how='inner')
                m = m.drop_duplicates(subset=['event_id','period','side'])
                if len(m):
                    d_close = m['decimal_close'].values
                    clv = np.where(m['side']=='over', m['decimal'].values/d_close-1, m['decimal'].values/d_close-1)
                    rec['clv_n'] = int(len(m))
                    rec['clv_mean_pct'] = float(100*np.nanmean(clv))
                    rec['clv_pos_share'] = float(np.nanmean(clv>0))
                    rec['line_move_mean'] = float(np.nanmean(np.where(m['side']=='over', m['line_close'].values-m['line'].values, m['line'].values-m['line_close'].values)))
                    rec['line_beat_share'] = float(np.nanmean(np.where(m['side']=='over', m['line'].values>m['line_close'].values, m['line'].values<m['line_close'].values)))
        rows.append(rec)
    # ---- all-quote calibration per family (the report's all_quote_calibration) ----
    allq = {}
    for fam, sub in df.groupby('family'):
        s2 = sub.copy()
        qo, qu, hold = devig(s2['over_decimal'], s2['under_decimal'])
        s2['qo']=qo
        pushish = s2['actual_total']==s2['line']
        nz = s2[~pushish & s2['qo'].notna()]
        if len(nz)==0: continue
        y = (nz['actual_total']>nz['line']).astype(float)
        allq[fam] = dict(n=int(len(nz)), mean_p_over=float(nz['p_over'].mean()),
                         mean_q_over=float(nz['qo'].mean()), hit_over=float(y.mean()),
                         gap_pp=float(100*(nz['p_over'].mean()-y.mean())),
                         brier_model=float(np.mean((nz['p_over']-y)**2)),
                         brier_book=float(np.mean((nz['qo']-y)**2)),
                         brier_delta=float(np.mean((nz['p_over']-y)**2)-np.mean((nz['qo']-y)**2)),
                         mean_hold_pct=float(100*np.nanmean(hold)))
    chk['all_quote_calibration'] = allq
    # max EV observed (why bets qualified or not)
    chk['max_point_ev'] = float(df['point_ev'].max()) if df['point_ev'].notna().any() else None
    chk['max_conservative_ev'] = float(df['conservative_ev'].max()) if df['conservative_ev'].notna().any() else None
    chk['rows_point_ev_ge_1pct'] = int((df['point_ev']>=0.01).sum())
    chk['rows_cons_ev_ge_1pct'] = int((df['conservative_ev']>=0.01).sum())
    chk['report_summary'] = {m: rep['markets'][m].get('summary') for m in rep.get('markets',{})}
    checks[sport] = chk

met = pd.DataFrame(rows)
col_order = ['sport','family','period','quote_kind','pred_rows','pred_events','n_bets','n_events_bet','n_nonpush',
             'wins','losses','pushes','hit_rate','roi','profit_units','mean_decimal','days',
             'day_ci_lo','day_ci_hi','game_ci_lo','game_ci_hi','iid_se','iid_t','p_one_sided_iid',
             'p_one_sided_day_cluster','mean_p_win','mean_q_book_side','mean_edge_pp','mean_hold_pct',
             'noedge_expected_roi','beats_book_hit','calib_gap_pp','brier_model_sel','brier_book_sel',
             'mae_mean_vs_line','mae_mean_vs_actual','bias_mean_vs_actual','mae_line_vs_actual',
             'clv_n','clv_mean_pct','clv_pos_share','line_move_mean','line_beat_share','epoch_rois']
met = met[[c for c in col_order if c in met.columns]]
met.to_csv(OUT/'backtest_metrics.csv', index=False, float_format='%.6g')
(OUT/'backtest_checks.json').write_text(json.dumps(checks, indent=1, default=str), encoding='utf-8')
print('wrote', OUT/'backtest_metrics.csv', len(met), 'rows')
print('wrote', OUT/'backtest_checks.json')
with pd.option_context('display.width', 300, 'display.max_columns', 60):
    print(met[met['n_bets']>0][['sport','family','n_bets','n_nonpush','hit_rate','roi','mean_decimal','day_ci_lo','day_ci_hi','mean_p_win','mean_q_book_side','mean_edge_pp','noedge_expected_roi','calib_gap_pp','clv_n','clv_mean_pct']].to_string())
