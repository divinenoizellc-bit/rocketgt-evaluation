import pandas as pd, numpy as np
from pathlib import Path
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
runs = {
 'nhl': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z',
 'nfl': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z',
 'cbb': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z',
 'cfb': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z',
}
def ts(s): return pd.to_datetime(s, errors='coerce', utc=True)
print("=== QUOTES: eligibility vs pregame timing ===")
for k, d in runs.items():
    q = pd.read_csv(d/'quotes.csv', low_memory=False)
    q['dec']=ts(q['decision_utc']); q['st']=ts(q['start_utc'])
    q['lead']=(q['st']-q['dec']).dt.total_seconds()/60
    q['elig']=q['quote_eligible'].astype(str).str.lower().isin(['true','1'])
    print('-'*100); print(k.upper())
    print(q.groupby(['quote_kind','elig'])['lead'].agg(['size','min','median','max']).to_string())
    post = q[(~q['elig']) & (q['lead']<0)]
    print('ineligible & post-start:', len(post), '| by kind:', post['quote_kind'].value_counts().to_dict())
    postE = q[(q['elig']) & (q['lead']<0)]
    print('ELIGIBLE & post-start:', len(postE), '| by kind:', postE['quote_kind'].value_counts().to_dict())
    if len(postE): print(postE[['event_id','date','period','quote_kind','book','decision_utc','start_utc','lead']].head(8).to_string())
    # exclusion reasons of ineligible
    print('exclusion reasons:', q.loc[~q['elig'],'exclusion_reason'].value_counts().head(8).to_dict())

print()
print("=== BETS: are qualified bets built on post-start quotes? ===")
for k, d in runs.items():
    b = pd.read_csv(d/'backtest_bets.csv', low_memory=False)
    b['dec']=ts(b['decision_utc']); b['st']=ts(b['start_utc']); b['lead']=(b['st']-b['dec']).dt.total_seconds()/60
    print(k.upper(), 'bets', len(b), '| families', b['family'].value_counts().to_dict(),
          '| lead min/med/max %.1f/%.1f/%.1f' % (b['lead'].min(), b['lead'].median(), b['lead'].max()),
          '| post-start bets:', int((b['lead']<0).sum()))
    if (b['lead']<0).any():
        print(b.loc[b['lead']<0, ['event_id','date','period','quote_kind','book','decision_utc','start_utc','lead','profit']].to_string())
