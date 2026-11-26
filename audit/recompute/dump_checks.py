import json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
c = json.loads((R/'audit/recompute/backtest_checks.json').read_text())
for sport, chk in c.items():
    print('='*110); print(sport)
    print(' rows', chk['pred_rows'], 'events', chk['pred_events'], 'qualified', chk['qualified_rows'])
    print(' q_by_family', chk['qualified_by_family'], '| q_by_side', chk['qualified_by_side'])
    print(' prob_sum_max_err', chk['prob_sum_max_abs_err'], '| pwin_err', chk['pwin_vs_pside_max_abs_err'],
          '| profit_recompute_diff', chk.get('profit_recompute_max_abs_diff'),
          '| sign_mismatch', chk.get('profit_sign_mismatch'),
          '| push_rows', chk.get('push_rows_recomputed'), '| p_push>0', chk.get('push_rows_p_push_gt0'))
    print(' dec<1.80', chk.get('bets_with_dec_lt_180'), '| p_push>0 but not push', chk.get('bets_with_PUSH_NOISE'))
    print(' max point_ev', chk['max_point_ev'], '| max cons_ev', chk['max_conservative_ev'],
          '| rows point>=1%', chk['rows_point_ev_ge_1pct'], '| rows cons>=1%', chk['rows_cons_ev_ge_1pct'])
    print(' epoch date bounds', json.dumps(chk.get('epoch_date_bounds')))
    for fam, v in chk['all_quote_calibration'].items():
        print('  ALLQ %-10s n=%-6d mean_p_over=%.4f mean_q_over=%.4f hit_over=%.4f gap_pp=%+.2f brierM=%.5f brierB=%.5f d=%+.5f hold%%=%.2f' % (
            fam, v['n'], v['mean_p_over'], v['mean_q_over'], v['hit_over'], v['gap_pp'], v['brier_model'], v['brier_book'], v['brier_delta'], v['mean_hold_pct']))
