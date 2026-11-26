import pandas as pd, numpy as np
from pathlib import Path
pd.set_option('display.width',250); pd.set_option('display.max_columns',50)
ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
paths = {
 "mlb":"staging/mlb_pipeline/out/backtest_predictions.csv",
 "nhl":"staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv",
 "nfl":"staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv",
 "cbb":"staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv",
 "cfb":"staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv",
}
for k,rel in paths.items():
    p=ROOT/rel
    print("="*120); print(k.upper())
    df = pd.read_csv(p, low_memory=False)
    print("rows", len(df))
    print("dtypes head:", {c:str(t) for c,t in list(df.dtypes.items())[:12]})
    print("period:", df['period'].value_counts().to_dict())
    print("quote_kind:", df['quote_kind'].value_counts().to_dict())
    print("family:", df['family'].value_counts(dropna=False).to_dict())
    print("book:", df['book'].value_counts(dropna=False).head(8).to_dict())
    print("qualified:", df['qualified'].value_counts(dropna=False).to_dict())
    print("side:", df['side'].value_counts(dropna=False).to_dict())
    print("season range:", df['season'].min(), df['season'].max(), "| date range:", df['date'].min(), df['date'].max())
    print("profit describe:\n", df['profit'].describe())
    print("profit nonzero rows:", int((df['profit'].fillna(0)!=0).sum()))
    q = df[df['qualified'].astype(str).str.lower().isin(['true','1'])]
    print("QUALIFIED rows:", len(q), "games:", q['event_id'].nunique(), "profit nonzero:", int((q['profit'].fillna(0)!=0).sum()))
    if len(q):
        print(q[['event_id','date','period','quote_kind','line','side','decimal','p_win','point_ev','conservative_ev','profit','family']].head(6).to_string())
    print("sample unqualified profit:", df[~df['qualified'].astype(str).str.lower().isin(['true','1'])]['profit'].dropna().unique()[:5])
