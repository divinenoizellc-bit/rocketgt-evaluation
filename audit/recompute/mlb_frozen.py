import pandas as pd, numpy as np, json
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
# 1) MLB predictions null profile
m = pd.read_csv(R/'staging/mlb_pipeline/out/backtest_predictions.csv', low_memory=False)
print('MLB rows', len(m))
nn = m.notna().sum()
print('MLB non-null counts by column:')
for c in m.columns:
    print('   %-24s %d' % (c, nn[c]))
print('MLB sample rows:')
print(m[['event_id','date','period','quote_kind','line','actual_total','p_over','p_under','p_push','point_ev_over','conservative_ev_over','qualified','side','decimal','profit','family']].head(4).to_string())
print('MLB book value counts', m['book'].value_counts().to_dict())
# 2) frozen model calibration parameters per sport
print()
for name, rel in [('mlb','staging/mlb_pipeline/out/frozen_model.json'),
                  ('nhl','staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/frozen_model.json'),
                  ('nfl','staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/frozen_model.json'),
                  ('cbb','staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/frozen_model.json'),
                  ('cfb','staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/frozen_model.json')]:
    d = json.loads((R/rel).read_text(encoding='utf-8-sig'))
    print('='*90); print(name.upper(), 'keys:', list(d.keys()))
    cal = d.get('calibration', {})
    print('  calibration params:', cal.get('parameters'), 'names:', cal.get('names'))
    print('  dev rows/days:', cal.get('development_nonpush_rows'), cal.get('development_days'), '| logloss:', cal.get('development_logloss_penalized'))
    cm = d.get('count_model', {})
    print('  count_model keys:', list(cm.keys()))
    for k in ('features','coefficients','beta','dispersion','alpha','intercept','minimum_total','mean_definition'):
        if k in cm: print('   ', k, '=', json.dumps(cm[k])[:300])
    print('  count_parameter_draws shape:', np.asarray(d.get('count_parameter_draws')).shape if 'count_parameter_draws' in d else None)
    print('  calibration_parameter_draws shape:', np.asarray(d.get('calibration_parameter_draws')).shape if 'calibration_parameter_draws' in d else None)
    print('  selection/other keys:', {k: str(v)[:160] for k,v in d.items() if k not in ('count_model','calibration','count_parameter_draws','calibration_parameter_draws')})
