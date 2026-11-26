"""Final statistics: power, multiplicity, CLV significance, MAE, calibration detail."""
import pandas as pd, numpy as np, json
from pathlib import Path
from scipy import stats
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = R/'audit/recompute'
met = pd.read_csv(OUT/'backtest_metrics.csv')
skill = json.loads((OUT/'backtest_skill.json').read_text())
res = {}

# ---------- CLV significance + MAE for each bet cohort ----------
runs = {
 'NHL': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
 'NFL': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv',
 'CBB': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv',
 'CFB': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv',
 'MLB': R/'staging/mlb_pipeline/out/backtest_predictions.csv',
}
extra = {}
for sp, p in runs.items():
    df = pd.read_csv(p, low_memory=False)
    df['qual'] = df['qualified'].astype(str).str.lower().isin(['true','1'])
    df['side'] = df['side'].astype(str).str.lower()
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    for c in ('over_decimal','under_decimal','line','actual_total','p_over','p_push','profit','mean_count_model','decimal','p_win_conditional','q_over_conditional'):
        df[c] = pd.to_numeric(df.get(c), errors='coerce')
    b = df[df['qual']].copy()
    io = 1/df['over_decimal']; iu = 1/df['under_decimal']; df['q_over']=io/(io+iu); df['q_under']=iu/(io+iu)
    e = {}
    if len(b):
        # MAE / bias on the selected bets
        e['mae_model_vs_actual'] = float(np.mean(np.abs(b['mean_count_model']-b['actual_total'])))
        e['mae_line_vs_actual'] = float(np.mean(np.abs(b['line']-b['actual_total'])))
        e['bias_model_vs_actual'] = float(np.mean(b['mean_count_model']-b['actual_total']))
        e['mae_model_vs_line'] = float(np.mean(np.abs(b['mean_count_model']-b['line'])))
        # selected calibration gap on nonpush
        nz = b[b['profit']!=0]
        e['sel_calib_gap_pp'] = float(100*(nz['p_win_conditional'].mean()-(nz['profit']>0).mean()))
        # calibration deciles of p_win_conditional
        nz2 = nz.assign(win=(nz['profit']>0).astype(float))
        try:
            qb = pd.qcut(nz2['p_win_conditional'], 5, duplicates='drop')
            e['calib_bins'] = nz2.groupby(qb, observed=True).agg(n=('win','size'), p=('p_win_conditional','mean'), hit=('win','mean')).reset_index(drop=True).round(4).to_dict('records')
        except Exception:
            e['calib_bins']=None
        # CLV significance
        fam = b['family'].iloc[0]
        close = df[df['family']==fam.replace('_open','_close')]
        if len(close):
            m = b.merge(close[['event_id','period','over_decimal','under_decimal']], on=['event_id','period'], suffixes=('','_c')).drop_duplicates(['event_id','period'])
            if len(m)>2:
                dclose = np.where(m['side']=='over', m['over_decimal_c'], m['under_decimal_c'])
                clv = m['decimal'].values/dclose - 1
                t = clv.mean()/(clv.std(ddof=1)/np.sqrt(len(clv)))
                e['clv'] = dict(n=int(len(clv)), mean_pct=float(100*clv.mean()), sd=float(100*clv.std(ddof=1)),
                                t=float(t), p_two=float(2*stats.t.sf(abs(t), len(clv)-1)))
                # probability-space CLV: q_close - q_open (same side)
                io2=1/m['over_decimal_c']; iu2=1/m['under_decimal_c']; qoc=io2/(io2+iu2)
                qsc=np.where(m['side']=='over',qoc,1-qoc)
                io3=1/m['over_decimal']; iu3=1/m['under_decimal']; qoo=io3/(io3+iu3)
                qso=np.where(m['side']=='over',qoo,1-qoo)
                e['prob_clv_pp']=float(100*np.mean(qsc-qso))
    extra[sp]=e
res['cohort_extra']=extra

# ---------- power analysis ----------
def n_required(effect, sd=0.95, z=1.96, inflation=1.0):
    return int(np.ceil((z*sd/effect)**2 * inflation**2))
power = {}
for _, r in met.iterrows():
    inf = float(r['se_inflation']) if r['se_inflation']==r['se_inflation'] else 1.0
    power['%s_%s' % (r['sport'], r['family'])] = dict(
        observed_roi_pct=float(100*r['roi']), day_cluster_se_pp=float(100*r['day_cluster_se']),
        se_inflation=inf, n_bets=int(r['n_bets']),
        min_detectable_roi_pp_95=float(100*1.96*r['day_cluster_se']),
        n_needed_2pct=n_required(0.02, 0.95, 1.96, inf),
        n_needed_5pct=n_required(0.05, 0.95, 1.96, inf),
        power_to_detect_2pct_at_current_n=float(stats.norm.sf(1.96 - 0.02/(r['day_cluster_se'])) if r['day_cluster_se']>0 else np.nan),
    )
res['power']=power

# ---------- multiplicity ----------
fam_counts = {sp: len([f for f in skill[sp]['all_quote_skill']]) for sp in skill}
res['multiplicity'] = dict(
    family_cohorts_total=sum(fam_counts.values()),
    family_cohorts_nonzero_bets=int((met['n_bets']>0).sum()),
    dev_candidates_per_family=3,
    parameter_draws=192,
    alpha_map={
      'MLB': dict(primary=2, per_family_alpha=0.025/2/2, program_alpha_5sports=0.025/5/2/2),
      'NHL': dict(primary=4, per_family_alpha=0.025/4/2, program_alpha_5sports=0.025/5/2/4),
      'NFL': dict(primary=7, per_family_alpha=0.025/7/2, program_alpha_5sports=0.025/5/2/7),
      'CBB': dict(primary=3, per_family_alpha=0.025/3/2, program_alpha_5sports=0.025/5/2/3),
      'CFB': dict(primary=7, per_family_alpha=0.025/7/2, program_alpha_5sports=0.025/5/2/7),
    },
    families_per_sport=fam_counts,
)
# probability best result is chance
best = met.loc[met['roi'].idxmax()]
z = best['roi']/best['day_cluster_se']
p1 = float(stats.norm.sf(z))
k = int((met['n_bets']>0).sum())
p_fw_6 = float(1-(1-p1)**k)
p_fw_39 = float(1-(1-p1)**sum(fam_counts.values()))
res['best_result_is_chance'] = dict(sport=best['sport'], family=best['family'], roi_pct=float(100*best['roi']),
    day_cluster_se_pp=float(100*best['day_cluster_se']), z=float(z), one_sided_p=p1,
    n_nonzero_cohorts=k, fwer_6_cohorts=p_fw_6, fwer_39_families=p_fw_39)
# CFB 5-bet binomial
p_be = 1/2.06
res['cfb_5bet_test'] = dict(n=5, wins=3, breakeven=p_be,
    p_one_sided_binom=float(1-stats.binom.cdf(2,5,p_be)),
    two_sided_p=float(2*min(1-stats.binom.cdf(2,5,p_be), stats.binom.cdf(2,5,p_be))),
    roi_ci_pp=[-48.75, 107.5])
# CBB tests
cbb = met[(met['sport']=='CBB')].iloc[0]
res['cbb_claim_test'] = dict(n=int(cbb['n_bets']), n_nonpush=int(cbb['n_nonpush']), hit=float(cbb['hit_rate']),
    roi=float(cbb['roi']), roi_ci=[float(cbb['day_ci_lo']), float(cbb['day_ci_hi'])],
    t_day_cluster=float(cbb['t_day_cluster']), p_one_sided_day_cluster=float(cbb['p_one_sided_day_cluster']),
    iid_p=float(stats.t.sf(cbb['roi']/(cbb['iid_se']), int(cbb['n_bets'])-1)),
    iid_ci=[float(cbb['roi']-1.96*cbb['iid_se']), float(cbb['roi']+1.96*cbb['iid_se'])],
    breakeven_hit=float(1/cbb['mean_decimal']),
    min_n_for_2pct=int(np.ceil((1.96*0.95/0.02)**2)),
    min_n_for_5pct=int(np.ceil((1.96*0.95/0.05)**2)),
    min_n_for_2pct_day_cluster=int(np.ceil((1.96*0.95/0.02)**2*(cbb['se_inflation']**2))))
# conservative-EV gate falsification
g = []
for _, r in met.iterrows():
    g.append(dict(sport=r['sport'], family=r['family'], n=int(r['n_bets']), cons_ev_pct=float(100*r['mean_cons_ev']),
                  roi_pct=float(100*r['roi']), below=bool(r['roi'] < r['mean_cons_ev'])))
kbelow = sum(x['below'] for x in g); nt = len(g)
res['conservative_ev_gate'] = dict(per_cohort=g, below_count=kbelow, n_cohorts=nt,
    binom_p=float(1-stats.binom.cdf(kbelow-1, nt, 0.05)) if kbelow>0 else 1.0)
(OUT/'backtest_checks.json').write_text(json.dumps(res, indent=1, default=float), encoding='utf-8')
print(json.dumps({k: v for k, v in res.items() if k not in ('cohort_extra',)}, indent=1, default=float)[:6000])
print('\nCOHORT EXTRA:')
print(json.dumps(extra, indent=1, default=float)[:6000])
