import pandas as pd, numpy as np
from pathlib import Path
pd.set_option('display.width', 250)
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
runs = {
 'nhl': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z',
 'nfl': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z',
 'cbb': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z',
 'cfb': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z',
}

def ts(s):
    return pd.to_datetime(s, errors='coerce', utc=True)

for k, d in runs.items():
    print('='*120); print(k.upper())
    q = pd.read_csv(d/'quotes.csv', low_memory=False)
    print('quotes rows', len(q), '| quote_eligible:', q['quote_eligible'].value_counts(dropna=False).to_dict(),
          '| model_quote_selected:', q['model_quote_selected'].value_counts(dropna=False).to_dict())
    q['dec'] = ts(q['decision_utc']); q['st'] = ts(q['start_utc'])
    q['lead_min'] = (q['st']-q['dec']).dt.total_seconds()/60.0
    for qk in q['quote_kind'].unique():
        sub = q[q['quote_kind']==qk]
        print('  quote_kind=%s n=%d lead_min: min=%.1f p1=%.1f med=%.1f max=%.1f | neg_lead=%d | dec_missing=%d' % (
            qk, len(sub), sub['lead_min'].min(), sub['lead_min'].quantile(.01), sub['lead_min'].median(), sub['lead_min'].max(),
            int((sub['lead_min']<0).sum()), int(sub['dec'].isna().sum())))
    # duplicates per event/period/kind
    dup = q.groupby(['event_id','period','quote_kind']).size()
    print('  event/period/kind groups:', len(dup), 'max rows/group:', dup.max(), 'groups>1:', int((dup>1).sum()))
    multi = q.groupby(['event_id','period','quote_kind'])['book'].nunique()
    print('  groups with >1 book:', int((multi>1).sum()))
    # selected quote per group?
    sel = q[q['model_quote_selected'].astype(str).str.lower().isin(['true','1'])]
    print('  selected groups unique:', sel.groupby(['event_id','period','quote_kind']).ngroups, 'rows', len(sel))
    # features timestamps
    f = pd.read_csv(d/'features.csv', low_memory=False,
                    usecols=['event_id','period','quote_kind','decision_utc','start_utc','snapshot_date','feature_result_date','feature_available_assumed_utc','actual_total','model_quote_selected'])
    f['dec']=ts(f['decision_utc']); f['st']=ts(f['start_utc']); f['fa']=ts(f['feature_available_assumed_utc'])
    f['lead_min']=(f['st']-f['dec']).dt.total_seconds()/60
    f['feat_lead']=(f['st']-f['fa']).dt.total_seconds()/60
    print('  FEATURES rows', len(f), '| lead_min min/med/max: %.1f/%.1f/%.1f | neg=%d' % (f['lead_min'].min(), f['lead_min'].median(), f['lead_min'].max(), int((f['lead_min']<0).sum())))
    print('  feature_available lead min/med/max: %.1f/%.1f/%.1f | feat_after_start=%d | nan=%d' % (
        f['feat_lead'].min(), f['feat_lead'].median(), f['feat_lead'].max(), int((f['feat_lead']<0).sum()), int(f['fa'].isna().sum())))
    print('  snapshot_date sample:', f['snapshot_date'].dropna().head(3).tolist(), '| feature_result_date sample:', f['feature_result_date'].dropna().head(3).tolist())
    # check snapshot_date < date
    f['snap']=pd.to_datetime(f['snapshot_date'], errors='coerce', utc=True)
    f['gd']=pd.to_datetime(f['date'], errors='coerce', utc=True)
    print('  snapshot>=game_date count:', int((f['snap']>=f['gd']).sum()), 'of', int(f['snap'].notna().sum()))
