import json, os
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
reports = [
    ("nhl", ROOT + r"\staging\nhl_pipeline\runs\NHL-v1-20261012T061607Z\backtest_report.json"),
    ("nfl", ROOT + r"\staging\nfl_pipeline\runs\NFL-v1-20261012T064343Z\backtest_report.json"),
    ("cbb", ROOT + r"\staging\cbb_pipeline\runs\CBB-v1-20261012T070233Z\backtest_report.json"),
    ("cfb", ROOT + r"\staging\cfb_pipeline\runs\CFB-v1-20261012T071909Z\backtest_report.json"),
    ("mlb", ROOT + r"\staging\mlb_pipeline\out\backtest_report.json"),
]
out = {}
for sport, path in reports:
    if not os.path.exists(path):
        print(sport, "MISSING", path); continue
    d = json.load(open(path))
    print("=====", sport, d.get("overall_verdict"))
    rows = {}
    for k, v in d.get("markets", {}).items():
        s = v.get("summary", {})
        if s.get("bets"):
            ci = s.get("roi_day_cluster_95ci") or [None, None]
            fci = s.get("roi_family_adjusted_ci") or [None, None]
            rows[k] = dict(bets=s["bets"], wins=s.get("wins"), losses=s.get("losses"), pushes=s.get("pushes"),
                           roi=round(s["roi"], 5), point_ev=round(s.get("mean_point_ev", float("nan")), 5) if s.get("mean_point_ev") is not None else None,
                           cons_ev=round(s.get("mean_conservative_ev", float("nan")), 5) if s.get("mean_conservative_ev") is not None else None,
                           day_ci=[round(ci[0], 4) if ci[0] is not None else None, round(ci[1], 4) if ci[1] is not None else None],
                           fam_ci=[round(fci[0], 4) if fci[0] is not None else None, round(fci[1], 4) if fci[1] is not None else None],
                           signoff=v.get("sign_off", {}).get("statistical_point_and_interval_bars_pass"),
                           calib={kk: vv for kk, vv in (v.get("selected_bet_calibration") or {}).items() if kk in ("n_nonpush", "overall_gap_pp", "worst_supported_bin_gap_pp", "point_bar_pass", "simultaneous_bar_pass")},
                           dev_choice=(v.get("development_choice") or {}).get("selected"))
            print("  %-9s bets=%5d W/L/P=%s/%s/%s roi=%+7.2f%% pointEV=%+7.2f%% consEV=%+7.2f%% ci=[%s,%s] signoff=%s calib=%s" % (
                k, s["bets"], s.get("wins"), s.get("losses"), s.get("pushes"), 100 * s["roi"],
                100 * (s.get("mean_point_ev") or float("nan")), 100 * (s.get("mean_conservative_ev") or float("nan")),
                None if ci[0] is None else round(100 * ci[0], 2), None if ci[1] is None else round(100 * ci[1], 2),
                v.get("sign_off", {}).get("statistical_point_and_interval_bars_pass"), s.get("pushes")))
            if "selected_bet_calibration" in v:
                print("            calib:", rows[k]["calib"], "dev_choice:", rows[k]["dev_choice"])
    out[sport] = rows
json.dump(out, open(ROOT + r"\audit\recompute\staging_reports.json", "w"), indent=1)
