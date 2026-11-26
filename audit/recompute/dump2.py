import json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
reps = [
 ('mlb','staging/mlb_pipeline/out/backtest_report.json'),
 ('nhl','staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_report.json'),
 ('nfl','staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_report.json'),
 ('cbb','staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_report.json'),
 ('cfb','staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_report.json'),
]
for name, rel in reps:
    d = json.loads((R/rel).read_text(encoding='utf-8-sig'))
    print('#'*100); print(name.upper())
    p = d.get('protocol', {})
    print('PROTOCOL keys:', list(p.keys()))
    for k in ('train_source_seasons','development_source_seasons','heldout_source_seasons','epochs',
              'primary_families','secondary_exploratory','draws','bootstrap_draws',
              'frozen_before_holdout_profitability','frozen_before_holdout_evaluation',
              'prior_completed_pipeline_evaluations','retrospective_games_not_prospective_fresh',
              'minimum_decimal_price','minimum_conservative_ev','bars','candidate_selection','features'):
        if k in p:
            print(' ', k, '=', json.dumps(p[k])[:700])
    for mname, mv in d['markets'].items():
        s = mv['summary']; e = mv['epochs']
        c = mv.get('all_quote_calibration', {}); sc = mv.get('selected_bet_calibration', {})
        print('-- %s role=%s elig=%s split=%s' % (mname, mv.get('role'), mv.get('eligible_heldout_quotes'), json.dumps(mv.get('split_counts'))[:260]))
        print('   bets=%s W/L/P=%s/%s/%s roi=%s dec=%s days=%s games=%s ci=%s' % (s.get('bets'),s.get('wins'),s.get('losses'),s.get('pushes'),s.get('roi'),s.get('mean_decimal'),s.get('days'),s.get('games'),s.get('roi_day_cluster_95ci')))
        print('   epochs:', {k: (v.get('bets'), v.get('roi')) for k, v in e.items()})
        print('   cal_all: n=%s gap_pp=%s brier=%s ll=%s pass=%s/%s ci=%s' % (c.get('n_nonpush'),c.get('overall_gap_pp'),c.get('brier'),c.get('logloss'),c.get('point_bar_pass'),c.get('simultaneous_bar_pass'),c.get('signed_overall_error_simultaneous_ci')))
        print('   cal_sel: n=%s gap_pp=%s brier=%s pass=%s' % (sc.get('n_nonpush'),sc.get('overall_gap_pp'),sc.get('brier'),sc.get('point_bar_pass')))
        so = mv.get('sign_off', {})
        print('   signoff:', so.get('verdict'), '| reasons:', (so.get('reasons') or [])[:3])
        dc = mv.get('development_choice', {})
        print('   devchoice:', dc.get('selected'), json.dumps(dc.get('development_candidates'))[:300] if dc.get('development_candidates') else '')
        od = {k: v for k, v in mv.items() if k not in ('role','eligible_heldout_quotes','summary','epochs','all_quote_calibration','selected_bet_calibration','sign_off','development_choice','split_counts')}
        if od: print('   other:', json.dumps(od)[:400])
