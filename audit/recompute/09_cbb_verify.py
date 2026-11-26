import pandas as pd, numpy as np, os, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
GR = os.path.join(ROOT, "Game Results", "output")
STG = os.path.join(ROOT, "staging")

q = pd.read_csv(os.path.join(STG, "cbb_pipeline", "runs", "CBB-v1-20261012T070233Z", "quotes.csv"), low_memory=False)
print("quotes.csv rows:", len(q), "cols:", list(q.columns))
print("period value_counts:", q.period.value_counts().to_dict())
print("quote_kind:", q.quote_kind.value_counts().to_dict())
print("quote_eligible:", q.quote_eligible.value_counts().to_dict())
print("model_quote_selected:", q.model_quote_selected.value_counts().to_dict())
h1 = q[q.period == "h1"]
print("\nH1 rows:", len(h1), " line>100:", int((h1.line > 100).sum()), " max line:", h1.line.max())
print("H1 line>100 by quote_kind:", h1[h1.line > 100].quote_kind.value_counts().to_dict())
print("H1 line>100 quote_eligible:", h1[h1.line > 100].quote_eligible.value_counts().to_dict())
print("H1 line>100 model_quote_selected:", h1[h1.line > 100].model_quote_selected.value_counts().to_dict())
print("\nH1 line>100 sample:")
print(h1[h1.line > 100][["event_id","date","period","book","source_row","quote_kind","line","over_american","under_american","quote_eligible","model_quote_selected"]].head(8).to_string())
# holdout: which field marks holdout? check features
feat = pd.read_csv(os.path.join(STG, "cbb_pipeline", "runs", "CBB-v1-20261012T070233Z", "features.csv"), low_memory=False)
print("\nfeatures rows:", len(feat), "cols:", list(feat.columns))
for c in ["period", "quote_kind", "quote_eligible", "model_quote_selected", "season"]:
    print(c, feat[c].value_counts().head(10).to_dict())
# merge h1>100 quote rows to features by event_id+period+book+source_row
key = ["event_id", "period", "book", "source_row", "quote_kind"]
bad = h1[h1.line > 100]
m = bad.merge(feat, on=key, how="left", suffixes=("", "_f"))
print("\nbad h1 quotes merged to features rows:", len(m))
for c in ["season", "fg_total", "h1_total", "actual_total", "feature_available_assumed_utc", "snapshot_date"]:
    if c in m.columns:
        print(" ", c, "nonnull:", int(m[c].notna().sum()), "sample:", m[c].dropna().head(5).tolist())
print("\nbad h1 quotes season distribution:", bad.merge(feat[["event_id","period","book","source_row","quote_kind","season"]], on=key, how="left").season.value_counts().to_dict())
print("bad h1 quotes event count:", bad.event_id.nunique(), " events:", bad.event_id.unique()[:10].tolist())
print("bad h1 line distribution:", bad.line.describe().to_dict())
# holdout definition - check run config files
for fn in os.listdir(os.path.join(STG, "cbb_pipeline", "runs", "CBB-v1-20261012T070233Z")):
    p = os.path.join(STG, "cbb_pipeline", "runs", "CBB-v1-20261012T070233Z", fn)
    print("file:", fn, os.path.getsize(p))
