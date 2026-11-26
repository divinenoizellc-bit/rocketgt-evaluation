import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
# where do the Lead's quote-level extremes live?
mlb_q = pd.read_csv(R/'staging/mlb_pipeline/out/backtest_predictions.csv', low_memory=False)
mlb_q['line']=pd.to_numeric(mlb_q['line'],errors='coerce')
print('MLB predictions f5 line max', mlb_q[mlb_q.period=='f5']['line'].max(), '| rows line>12:', int((mlb_q[mlb_q.period=='f5']['line']>12).sum()))
cbb_q = pd.read_csv(R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/quotes.csv', low_memory=False)
cbb_q['line']=pd.to_numeric(cbb_q['line'],errors='coerce')
for per,s in cbb_q.groupby('period'):
    print('CBB quotes %-3s min %.1f max %.1f | <40: %d | >100: %d | >110: %d' % (per,s['line'].min(),s['line'].max(),int((s['line']<40).sum()),int((s['line']>100).sum()),int((s['line']>110).sum())))
mlbq = pd.read_csv(R/'staging/mlb_pipeline/out/predictions_tmp.csv') if False else None
# add artifact block to checks json
p = R/'audit/recompute/backtest_checks.json'
j = json.loads(p.read_text())
j['data_artifact_cbb_h1'] = dict(
  finding='1st-half "opening" totals contaminated at source; used unvalidated by the CBB pipeline',
  source_file='Game Results/output/ncaab_totals.csv',
  source_evidence={'event_3933838_2020-01-27': dict(full_game_open=129.5, first_half_open=128.0, first_half_close=62.5),
                   'event_3933862_2020-01-27': dict(full_game_open=144.0, first_half_open=142.0, first_half_close=69.5),
                   'event_3756655_2019-03-28': dict(full_game_open=126.5, first_half_open=589.0, first_half_close=57.5)},
  source_first_half_rows=46392, source_first_half_open_gt100=65, source_first_half_close_gt100=39,
  pipeline_quotes_h1_gt100=104, pipeline_quotes_h1_gt100_by_kind={'open':65,'close':39},
  all_eligible_and_selected=True, distinct_events=65, date_range=['2019-03-28','2025-02-19'], max_line=589.0,
  model_window_rows_gt100_by_season={'4662':1,'5892':22,'35279':1,'44306':80},
  bets_with_line_gt100=41, bets_with_line_gt100_wins=41, bets_with_line_gt100_roi=0.9091,
  bets_with_line_gt100_mean_line=142.9, bets_with_line_gt100_mean_actual=68.0,
  excluded_metrics={'n':509,'n_nonpush':494,'hit':0.5202,'roi':-0.003878,'day_ci':[-0.0834,0.0766],'p_roi_le0':0.534},
  excluded_line_le80={'n':437,'hit':0.5059,'roi':-0.030438,'day_ci':[-0.1157,0.0571],'p_roi_le0':0.748},
  season_44306={'all_roi':0.339381,'n_all':90,'excl_roi':-0.137314,'n_excl':49,'excl_line_le80_roi':-0.164056,'n_excl_le80':46},
  realized_edge_over_book_pp={'all_550':5.84,'excl_41':2.17},
  clv_excl={'n':455,'mean_pct':0.243,'t':2.35},
  generalization=dict(nhl_period_lines_58_5=dict(p1=5,p2=5,p3=5,qualified=0),
                      cbb_fg_min_line=15.5, mlb_f5_max_line_in_predictions=12.0,
                      note='no plausibility gate anywhere; only CBB h1 produced bets from an impossible line'))
p.write_text(json.dumps(j, indent=1, default=float), encoding='utf-8')
print('checks json updated:', p.stat().st_size, 'bytes')
