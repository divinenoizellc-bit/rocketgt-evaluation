"""Assemble the canonical audit/recompute/backtest_checks.json (accounting + skill + inference)."""
import pandas as pd, numpy as np, json, hashlib
from pathlib import Path
from scipy import stats

R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = R/'audit/recompute'
skill = json.loads((OUT/'backtest_skill.json').read_text())
met = pd.read_csv(OUT/'backtest_metrics.csv')
prev = json.loads((OUT/'backtest_checks.json').read_text())   # power/multiplicity/... from final_stats.py

RUNS = {
 'MLB': R/'staging/mlb_pipeline/out/backtest_predictions.csv',
 'NHL': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
 'NFL': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv',
 'CBB': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv',
 'CFB': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv',
}
acct = {}
for sp, p in RUNS.items():
    d = pd.read_csv(p, low_memory=False)
    d['qual'] = d['qualified'].astype(str).str.lower().isin(['true','1'])
    d['side'] = d['side'].astype(str).str.lower()
    for c in ('line','actual_total','decimal','profit','p_over','p_under','p_push','point_ev','conservative_ev'):
        d[c] = pd.to_numeric(d.get(c), errors='coerce')
    a = dict(rows=int(len(d)), events=int(d['event_id'].nunique()),
             families={k:int(v) for k,v in d['family'].value_counts().items()},
             qualified=int(d['qual'].sum()),
             qualified_by_family={k:int(v) for k,v in d.loc[d['qual'],'family'].value_counts().items()},
             qualified_by_side={k:int(v) for k,v in d.loc[d['qual'],'side'].value_counts().items()},
             max_point_ev=float(d['point_ev'].max()) if d['point_ev'].notna().any() else None,
             max_conservative_ev=float(d['conservative_ev'].max()) if d['conservative_ev'].notna().any() else None,
             prob_sum_max_abs_err=float(np.nanmax(np.abs(d['p_over']+d['p_under']+d['p_push']-1))))
    b = d[d['qual']]
    if len(b):
        over = b['side']=='over'
        push = b['actual_total']==b['line']
        won = np.where(over, b['actual_total']>b['line'], b['actual_total']<b['line'])
        expect = np.where(push, 0.0, np.where(won, b['decimal']-1.0, -1.0))
        a.update(bets=int(len(b)),
                 profit_recompute_max_abs_diff=float(np.max(np.abs(expect-b['profit'].fillna(0)))),
                 profit_sign_mismatch=int(np.sum(np.sign(expect)!=np.sign(b['profit'].fillna(0)))),
                 pushes=int(push.sum()), decimals_below_1_80=int((b['decimal']<1.80-1e-9).sum()),
                 mean_decimal=float(b['decimal'].mean()),
                 mean_point_ev=float(b['point_ev'].mean()),
                 mean_conservative_ev=float(b['conservative_ev'].mean()),
                 roi=float(b['profit'].fillna(0).mean()),
                 roi_minus_point_ev_pp=float(100*(b['profit'].fillna(0).mean()-b['point_ev'].mean())),
                 roi_minus_cons_ev_pp=float(100*(b['profit'].fillna(0).mean()-b['conservative_ev'].mean())))
    else:
        a['bets']=0
    acct[sp]=a

# live registry / picks verification (values read from files during audit)
live = dict(
  nba_MODEL_STATUS=dict(nba_multi='UNPROVEN', nhl_totals='LOSS', allowed_bet_statuses=['VALIDATED']),
  nhl_registry=dict(brier_model=0.251830148365507, brier_book=0.24901214689643392,
                    mae_model=1.881794976249111, mae_book=1.875,
                    top10=dict(n=802, hit=0.5411471321695761, edge=0.02359862814268659, p=0.08932477530765293, roi=0.013208953847006672),
                    top25=dict(n=1942, hit=0.5520082389289392, edge=0.03854987369806284, p=0.00030938510484423976, roi=0.04267619881744382),
                    all=dict(n=7633, hit=0.5206340888248395, edge=0.013692319707130461, p=0.008242393213613308, roi=-0.0040450984431552464),
                    gap_bucket_nonmonotone={'(-0.001,0.1]': -0.0261, '(0.1,0.2]': -0.0205, '(0.2,0.3]': -0.0235,
                                            '(0.3,0.5]': -0.0161, '(0.5,0.75]': 0.0809, '(0.75,1.0]': -0.0081, '(1.0,99]': -0.0113}),
  nba_registry=dict(brier_model=0.25896489158889385, brier_book=0.24995854618890628,
                    mae_model=15.005748116598182, mae_book=14.506824644549763,
                    totals_tiers={'top10': 0.0884191699611635, 'top25': 0.005586929292875365, 'top50': -0.03795684607406871, 'all': -0.02998304385359005},
                    totals_per_season_roi={'2021': -0.04426767836349658, '2022': -0.019016017047712573, '2023': -0.010404897319947782, '2024': -0.046158807228272467},
                    spreads_all_roi=-0.08351651842439645, h2h_all_roi=-0.008133395719923452),
  picks=dict(nba_rows=158, nba_files=16, nba_bet_status_values=['TEST ONLY - NOT FOR BETTING'], nba_model_status_values=['UNPROVEN'],
             nhl_rows=259, nhl_files=21, nhl_bet_status_nulls=259, nhl_model_status_values=['LOSS'],
             nhl_duplicate_slate_file='2026-10-20_nhl_rederived_vimatch.csv',
             latest_nba=dict(n_plays=10, n_pass=3, min_decimal_pass=1.9091, min_ev_pass=0.02614),
             latest_nhl=dict(n_plays=17, n_pass=1, min_decimal_pass=2.14, min_ev_pass=0.08455),
             csv_apply_send_filter=False, note='CSV = candidate list, no odds floor/EV gate (per .md header); filter only in latest_plays.json')
)
nba_pilot = dict(markets={'FG total': dict(bets=5028, hit=0.498, breakeven=0.523, roi=-0.048, ci=[-0.074,-0.021]),
                          '1H total': dict(bets=5601, hit=0.498, breakeven=0.522, roi=-0.047, ci=[-0.071,-0.022]),
                          '1Q total': dict(bets=5280, hit=0.499, breakeven=0.522, roi=-0.043, ci=[-0.069,-0.017]),
                          'FG spread (price assumed 1.909)': dict(bets=1529, hit=0.482, breakeven=0.524, roi=-0.078, ci=[-0.126,-0.031])},
                    fg_calibration=dict(n=6424, brier=0.2602, brier_coinflip=0.25, overall_gap_pp=1.32, worst_bin_gap_pp=23.3,
                                        bins_observed=[0.493,0.506,0.506,0.500,0.508,0.498]),
                    mae=dict(model=14.715, closing_line=14.234))
chronology = dict(
  NHL=dict(dev_last='2022-06-26', heldout_first='2022-10-07', heldout_games_before_dev_last=0),
  NFL=dict(dev_last='2022-02-13', heldout_first='2022-09-08', heldout_games_before_dev_last=0),
  CBB=dict(dev_last='2022-04-04', heldout_first='2022-02-02', heldout_games_before_dev_last=5),
  CFB=dict(dev_last='2022-01-10', heldout_first='2022-08-27', heldout_games_before_dev_last=0, unallocated_season_86270_games=53))
runs_reuse = dict(NFL=dict(note='failed run 064120Z and completed run 064343Z share byte-identical predictions/bets/games/quotes/features',
                           pred_sha256_16_064120='898CC964DAA0B86B', pred_sha256_16_064343='898CC964DAA0B86B',
                           bets_sha256_16='291BE5F33199C906', completed_run_prior_evaluations=1),
                  NHL=dict(note='failed build run 061455Z (TypeError in build_games) then full run 061607Z'),
                  MLB=dict(note='MLB_RESULTS.md records one repair (cutoff corrected to 2025-06-15) before the retained run; earlier artifacts not retained'))

out = dict(
  audit='task-3 backtest/leakage/overfitting',
  generated='2026-11-11',
  recompute_scope=dict(prediction_files={k: str(v.relative_to(R)) for k,v in RUNS.items()},
                       bets_total=int(met['n_bets'].sum()), cohorts_with_bets=int((met['n_bets']>0).sum()),
                       families_examined=int(sum(len(v['all_quote_skill']) for v in skill.values()))),
  accounting=acct,
  skill_all_quotes=skill,
  cohorts=met.to_dict('records'),
  power=prev['power'], multiplicity=prev['multiplicity'], best_result_is_chance=prev['best_result_is_chance'],
  cfb_5bet_test=prev['cfb_5bet_test'], cbb_claim_test=prev['cbb_claim_test'],
  conservative_ev_gate=prev['conservative_ev_gate'],
  cohort_extra=prev['cohort_extra'],
  live_models=live, nba_pilot=nba_pilot, chronology=chronology, rerun_and_holdout=reuse if False else runs_reuse,
  pooled_aggregate=dict(bets=7195, profit_units=-193.4, roi=-0.02689,
                        components='NHL 1099/-0.08%, NFL 447/+1.24%, CBB 550/+6.42%, CFB 5/+24%, NBA pilot 5028/-4.8%, NBA v2 66/+10.1%'),
)
(OUT/'backtest_checks.json').write_text(json.dumps(out, indent=1, default=float), encoding='utf-8')
print('wrote', OUT/'backtest_checks.json', (OUT/'backtest_checks.json').stat().st_size, 'bytes')
print(json.dumps(acct, indent=1, default=float)[:3000])
