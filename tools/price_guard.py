"""Pre-bet price guard for the Sports RocketGT daily packages.

Reads the latest picks and asks ESPN's public scoreboard for the current
DraftKings total, then flags anything the user should not bet at the displayed
price: game started, line moved, price below the 1.80 floor, EV below 1%, or no
current quote. Read-only; no placement.

    python tools/price_guard.py --sport nba
    python tools/price_guard.py --sport nhl --allow-started
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from period_bounds import in_bounds
except ImportError:  # running as a module
    from tools.period_bounds import in_bounds

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
DEFAULT_PICKS = {
    "nba": ROOT / "nba_daily" / "picks" / "latest_plays.json",
    "nhl": ROOT / "nhl_daily" / "picks" / "latest_plays.json",
}
ESPN_PATH = {"nba": "basketball/nba", "nhl": "hockey/nhl"}
MIN_DECIMAL = 1.80
MIN_EV = 0.01


def american_to_decimal(a) -> float | None:
    try:
        a = float(a)
    except (TypeError, ValueError):
        return None
    if a == 0 or abs(a) < 100:
        return None
    return 1.0 + a / 100.0 if a > 0 else 1.0 + 100.0 / abs(a)


def fetch_scoreboard(sport: str, yyyymmdd: str) -> list[dict]:
    url = (f"https://site.api.espn.com/apis/site/v2/sports/{ESPN_PATH[sport]}/scoreboard"
           f"?dates={yyyymmdd}&limit=100")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 sports-rocketgt-guard"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("events", [])


def parse_event(e: dict) -> dict:
    comp = (e.get("competitions") or [{}])[0]
    odds_list = comp.get("odds") or []
    odds = next((o for o in odds_list if "Draft Kings" in str((o.get("provider") or {}).get("name", ""))),
                odds_list[0] if odds_list else {})
    total = odds.get("total") or {}
    over = ((total.get("over") or {}).get("close") or {})
    under = ((total.get("under") or {}).get("close") or {})
    return {
        "event_id": str(e.get("id", "")),
        "name": e.get("name", ""),
        "commence_utc": e.get("date"),
        "state": ((e.get("status") or {}).get("type") or {}).get("state", ""),
        "detail": ((e.get("status") or {}).get("type") or {}).get("detail", ""),
        "book": (odds.get("provider") or {}).get("name", ""),
        "over_under": odds.get("overUnder"),
        "over_odds": over.get("odds"),
        "under_odds": under.get("odds"),
        "spread": odds.get("spread"),
    }


def load_picks(sport: str, path: Path | None) -> tuple[list[dict], str | None]:
    p = path or DEFAULT_PICKS[sport]
    if p.suffix.lower() == ".json":
        j = json.loads(p.read_text(encoding="utf-8"))
        return j.get("plays", []), j.get("date") or j.get("slate_et") or j.get("slate_mst")
    import csv
    with p.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        out.append({
            "event_id": r.get("event_id"), "game": r.get("game") or f"{r.get('away','')} @ {r.get('home','')}",
            "side": r.get("side"), "line": r.get("book_line") or r.get("pick_line"),
            "price": r.get("pick_price") or r.get("price"),
            "decimal": r.get("decimal"), "cal_hit_prob": r.get("cal_hit_prob"),
            "tier": r.get("tier"), "commence_utc": r.get("commence_utc"),
        })
    return out, None


def guard(sport: str, picks: list[dict], events: dict[str, dict], allow_started: bool) -> list[dict]:
    now = datetime.now(timezone.utc)
    rows = []
    for pk in picks:
        eid = str(pk.get("event_id", ""))
        ev = events.get(eid)
        row = {
            "event_id": eid, "game": pk.get("game", ""), "side": pk.get("side"),
            "pick_line": _num(pk.get("line")), "pick_decimal": _num(pk.get("decimal")),
            "cal_hit_prob": _num(pk.get("cal_hit_prob")), "tier": pk.get("tier"),
            "current_line": None, "current_decimal": None, "ev_now": None,
            "line_delta": None, "status": [], "detail": "",
        }
        if ev is None:
            row["status"].append("NO_EVENT")
            row["detail"] = "not on ESPN board"
            rows.append(row); continue
        row["detail"] = ev.get("detail", "")
        if row["pick_line"] is not None and not in_bounds(sport, "fg", row["pick_line"]):
            row["status"].append("LINE_IMPLAUSIBLE")
        started = ev.get("state") == "in" or (ev.get("commence_utc") and _dt(ev["commence_utc"]) < now)
        if started and not allow_started:
            row["status"].append("STARTED")
            rows.append(row); continue
        ou = _num(ev.get("over_under"))
        price = ev.get("over_odds") if row["side"] == "over" else ev.get("under_odds")
        dec = american_to_decimal(price)
        row["current_line"] = ou
        row["current_decimal"] = round(dec, 4) if dec else None
        if ou is None or dec is None:
            row["status"].append("NO_QUOTE")
            rows.append(row); continue
        if row["pick_line"] is not None:
            delta = (ou - row["pick_line"]) if row["side"] == "over" else (row["pick_line"] - ou)
            row["line_delta"] = round(delta, 2)
            if abs(delta) > 1e-9:
                row["status"].append("LINE_MOVED")
        if row["pick_decimal"] and dec < row["pick_decimal"] - 1e-9:
            row["status"].append("PRICE_WORSE")
        if dec < MIN_DECIMAL:
            row["status"].append("FLOOR")
        if row["cal_hit_prob"] is not None:
            row["ev_now"] = round(row["cal_hit_prob"] * dec - 1.0, 4)
            if row["ev_now"] < MIN_EV:
                row["status"].append("EV_NEG")
        if not row["status"]:
            row["status"].append("OK")
        rows.append(row)
    return rows


def _num(v):
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def render_md(sport: str, rows: list[dict], picks_date: str | None) -> str:
    lines = [f"# Price guard — {sport.upper()}", "",
             f"Generated: {datetime.now(timezone.utc).isoformat()} · picks date: {picks_date or 'unknown'}",
             "", "| game | side | pick line/dec | current line/dec | line Δ | EV now | status |",
             "|---|---|---:|---:|---:|---:|---|"]
    for r in rows:
        lines.append(
            f"| {r['game']} | {r['side']} | {_fmt(r['pick_line'])} / {_fmt(r['pick_decimal'])} | "
            f"{_fmt(r['current_line'])} / {_fmt(r['current_decimal'])} | {_fmt(r['line_delta'])} | "
            f"{(r['ev_now'] * 100):+.1f}% | {', '.join(r['status'])} |" if r['ev_now'] is not None else
            f"| {r['game']} | {r['side']} | {_fmt(r['pick_line'])} / {_fmt(r['pick_decimal'])} | "
            f"{_fmt(r['current_line'])} / {_fmt(r['current_decimal'])} | {_fmt(r['line_delta'])} | — | {', '.join(r['status'])} |"
        )
    lines += ["", "**OK** means the current DraftKings price still clears the stated 1.80/1% filter "
              "at the same/acceptable line. It is not a recommendation; the model is unvalidated.", ""]
    return "\n".join(lines)


def _fmt(v):
    return "—" if v is None else (f"{v:g}" if isinstance(v, (int, float)) else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True, choices=["nba", "nhl"])
    ap.add_argument("--picks-file", default=None)
    ap.add_argument("--date", default=None, help="YYYY-MM-DD slate date (ET); default from picks file")
    ap.add_argument("--allow-started", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "reports" / "price_guard"))
    args = ap.parse_args()
    picks, picks_date = load_picks(args.sport, Path(args.picks_file) if args.picks_file else None)
    date = args.date or picks_date
    if not date:
        raise SystemExit("no picks date; pass --date YYYY-MM-DD")
    # Fetch the slate date and the next day (evening ET games may be next UTC day).
    events = {}
    for offset in (0, 1):
        d = (datetime.strptime(date, "%Y-%m-%d") + timedelta(days=offset)).strftime("%Y%m%d")
        try:
            for e in fetch_scoreboard(args.sport, d):
                events[str(e.get("id", ""))] = parse_event(e)
        except Exception as exc:  # network failure must not hide the picks
            print(f"[guard] fetch {d} failed: {exc}")
    rows = guard(args.sport, picks, events, args.allow_started)
    outdir = Path(args.out); outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (outdir / f"guard_{args.sport}_{stamp}.json").write_text(
        json.dumps({"sport": args.sport, "date": date, "rows": rows}, indent=1, default=str), encoding="utf-8")
    md = render_md(args.sport, rows, picks_date)
    (outdir / f"guard_{args.sport}_{stamp}.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
