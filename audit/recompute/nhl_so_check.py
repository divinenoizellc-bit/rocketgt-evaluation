import json, sqlite3
from pathlib import Path
import numpy as np, pandas as pd
con = sqlite3.connect("file:C:/Users/psand/Desktop/Sports RocketGT/nhl_daily/data/srgt_nhl.db?mode=ro", uri=True)
g = pd.read_sql("select * from games", con)
pj = g.periods_json.map(json.loads)
keys = sorted({k for d in pj for k in d})
print("period keys:", keys)
g["reg_for"] = pj.map(lambda d: d.get("home_score_regulation", np.nan) + d.get("away_score_regulation", np.nan))
g["ot_for"] = pj.map(lambda d: (d.get("home_score_overtime") or 0) + (d.get("away_score_overtime") or 0))
g["so_h"] = pj.map(lambda d: d.get("home_score_shootout"))
g["so_a"] = pj.map(lambda d: d.get("away_score_shootout"))
g["fg_for"] = pj.map(lambda d: d.get("home_score_full_game", np.nan) + d.get("away_score_full_game", np.nan))
print("n rows", len(g))
print("rows with non-null shootout:", int(g.so_h.notna().sum() + g.so_a.notna().sum()))
print("shootout game counts by season:")
so = g[g.so_h.notna() | g.so_a.notna()]
print(so.season.value_counts().sort_index().to_string())
print()
print("comparison on shootout games: col_total vs reg+ot vs full_game")
so = so.assign(col_total=so.home_score + so.away_score)
print(so[["date", "home", "away", "home_score", "away_score", "reg_for", "ot_for", "so_h", "so_a", "fg_for"]].head(15).to_string())
print()
print("all games: col_total == reg+ot?", int((g.home_score + g.away_score == g.reg_for + g.ot_for).sum()), "/", len(g))
print("all games: col_total == full_game?", int((g.home_score + g.away_score == g.fg_for).sum()), "/", len(g))
print("all games: full_game == reg+ot?", int((g.fg_for == g.reg_for + g.ot_for).sum()), "/", len(g))
print("so games: col_total vs reg+ot diff counts:", (so.home_score + so.away_score - so.reg_for - so.ot_for).value_counts().to_dict())
print("so games: fg vs reg+ot diff counts:", (so.fg_for - so.reg_for - so.ot_for).value_counts().to_dict())
print()
# how often is the total exactly at an integer line in the odds history
o = pd.read_sql("select * from odds_history", con)
print("odds int line share:", float(np.isclose(o.line, np.round(o.line)).mean()), "n", len(o))
# push frequency: actual total equals line on integer lines
jj = g.assign(d=pd.to_datetime(g.date).dt.date).merge(
    o.assign(d=pd.to_datetime(o.timestamp).dt.date)[["d", "home", "away", "line"]] if False else pd.DataFrame(),
    how="left")
con.close()
