"""04-enhancements math: break-even, EV tolerances, sample sizes, Kelly/drawdown, CBB re-check.
Read-only arithmetic; writes nothing outside audit/recompute.
"""
import json
import numpy as np
from scipy import stats

out = {}
dec = lambda a: (1 + a / 100) if a > 0 else (1 + 100 / abs(a))

# ---------- 1. price / hold / break-even ----------
print('=' * 70)
print('1. PRICE MATH')
rows = []
for a in (110, 105, 100, -105, -110, -115, -120, -125, -130, -135, -150):
    d = dec(a)
    rows.append((a, round(d, 4), round(100 / d, 3)))
print('%-7s %-8s %-10s' % ('American', 'Decimal', 'BreakEven%'))
for r in rows:
    print('%-7s %-8s %-10s' % r)

pairs = [(1.80, 1.80), (1.909, 1.909), (1.80, 2.00), (1.87, 1.95), (1.91, 1.91), (1.95, 1.87)]
print('\n2-way hold = (1/da + 1/db - 1)')
out['holds'] = {}
for a, b in pairs:
    hold = (1 / a + 1 / b - 1)
    out['holds'][f'{a}/{b}'] = round(100 * hold, 3)
    print('  %.3f/%.3f -> overround %.3f%%  hold %.3f%%' % (a, b, 100 * (1 / a + 1 / b), 100 * hold))

# ---------- 2. EV thresholds ----------
print('\n' + '=' * 70)
print('2. REQUIRED TRUE PROBABILITY FOR AN EV BAR (p >= (1+EV)/d)')
out['p_req'] = {}
for d in (1.80, 1.909, 1.9146, 1.95, 2.00):
    row = {}
    for ev in (0.0, 0.01, 0.02, 0.03):
        row[f'ev{int(ev*100)}'] = round(100 * (1 + ev) / d, 3)
    out['p_req'][str(d)] = row
    print('  d=%.4f  EV0%%:%.3f%%  EV1%%:%.3f%%  EV2%%:%.3f%%  EV3%%:%.3f%%' % (d, row['ev0'], row['ev1'], row['ev2'], row['ev3']))

# probability error -> EV error; and 5th-pctile conservative gate
print('\nProbability-error amplification (dEV = d * dp):')
out['ev_per_pp'] = {str(d): round(d, 3) for d in (1.80, 1.909, 1.95, 2.00)}
for d in (1.80, 1.909, 1.95):
    print('  d=%.3f : 1pp prob error = %.3f pp of EV' % (d, 100 * d * 0.01))
print('\n5th-percentile conservative EV gate: point EV needed = bar + 1.645*d*sd_p')
out['conservative_gate'] = {}
for d in (1.80, 1.909):
    for sd in (0.0025, 0.005, 0.01, 0.015):
        need = 0.01 + 1.645 * d * sd
        out['conservative_gate'][f'{d}_{sd}'] = round(100 * need, 3)
        print('  d=%.3f sd_p=%.2fpp -> need point EV >= %.2f%%' % (d, 100 * sd, 100 * need))
print('\nMax sd_p for a 1%%-EV filter with 5%% false-positive rate (one-sided): d*sd_p*1.645 = 0.01')
for d in (1.80, 1.909, 1.95):
    print('  d=%.3f -> sd_p <= %.3f pp' % (d, 100 * 0.01 / (1.645 * d)))

# ---------- 3. sample size for ROI ----------
print('\n' + '=' * 70)
print('3. SAMPLE SIZE TO PROVE ROI > 0 (one-sided)')
print('   Var(unit PnL) = p(1-p)d^2 ; n = (z_a+z_b)^2 * var / mu^2')


def n_roi(d, p, mu, alpha=0.05, power=0.8):
    var = p * (1 - p) * d * d
    za = stats.norm.ppf(1 - alpha)
    zb = stats.norm.ppf(power)
    return (za + zb) ** 2 * var / mu ** 2, var


out['n_roi'] = {}
for d in (1.80, 1.909, 1.9146):
    pb = 1 / d
    for mu in (0.01, 0.02, 0.05):
        for alpha, power in ((0.05, 0.80), (0.05, 0.90), (0.025, 0.80)):
            n, var = n_roi(d, pb, mu, alpha, power)
            out['n_roi'][f'{d}_{mu}_{alpha}_{power}'] = int(np.ceil(n))
            if power == 0.8 and alpha == 0.05:
                print('  d=%.4f edge=%.0f%% 80%% power a=0.05 -> n=%6d  (sd=%.4f)' % (d, 100 * mu, np.ceil(n), var ** 0.5))
print('  --- 90% power / family alpha 0.025 ---')
for d in (1.80, 1.909, 1.9146):
    pb = 1 / d
    for mu in (0.01, 0.02):
        n, _ = n_roi(d, pb, mu, 0.05, 0.90)
        n2, _ = n_roi(d, pb, mu, 0.025, 0.80)
        print('  d=%.4f edge=%.0f%% -> 90%%power n=%6d ; a=0.025/80%% n=%6d' % (d, 100 * mu, np.ceil(n), np.ceil(n2)))

# design effect from the CBB day-cluster interval
print('\nDesign effect (day clustering), inferred from CBB h1_open:')
n, wins, losses, pushes = 550, 298, 237, 15
mean_dec = 1.914574114949609
pnl = wins * (mean_dec - 1) - losses
roi = pnl / n
print('  recomputed ROI = %.2f units / %d bets = %.4f%%' % (pnl, n, 100 * roi))
p_nonpush = wins / (wins + losses)
se_iid = np.sqrt(p_nonpush * (1 - p_nonpush)) / np.sqrt(wins + losses)
ci_lo, ci_hi = -0.0629, 0.2065
se_cluster = (ci_hi - ci_lo) / (2 * 1.96) / (mean_dec - 1) if False else None
half = (ci_hi - ci_lo) / 2 / (mean_dec)  # ROI half-width in prob terms approx
print('  reported day-cluster CI [%.2f%%, %.2f%%] -> half-width %.2f pp' % (100 * ci_lo, 100 * ci_hi, 100 * (ci_hi - ci_lo) / 2))
# iid ROI sd: unit pnl sd under p=0.557 d=1.9146
var_unit = p_nonpush * (1 - p_nonpush) * mean_dec ** 2
sd_unit = var_unit ** 0.5
se_roi_iid = sd_unit / np.sqrt(n)
print('  unit-PnL sd=%.4f -> iid SE(ROI)=%.4f (%.2f pp); reported SE=%.2f pp -> design effect=%.2f, n_eff=%.0f'
      % (sd_unit, se_roi_iid, 100 * se_roi_iid, 100 * (ci_hi - ci_lo) / 2 / 1.96,
         100 * (ci_hi - ci_lo) / 2 / 1.96 / (100 * se_roi_iid), ((2 * 1.96 * se_roi_iid / (ci_hi - ci_lo)) ** 2) * n))
deff = ((ci_hi - ci_lo) / 2 / 1.96) / se_roi_iid
out['cbb'] = dict(bets=n, wins=wins, losses=losses, pushes=pushes, mean_decimal=mean_dec, roi_pct=round(100 * roi, 3),
                  p_nonpush=round(p_nonpush, 4), sd_unit=round(sd_unit, 4), se_roi_iid=round(se_roi_iid, 4),
                  reported_ci=[ci_lo, ci_hi], design_effect=round(deff, 3), n_eff=round(n / deff, 1))
# ROI if only 1.80 were available
for d_try in (1.80, 1.909, 1.9146):
    alt = (wins * (d_try - 1) - losses) / n
    print('  ROI if every pick were priced at %.4f : %.3f%%' % (d_try, 100 * alt))
    out['cbb'][f'roi_at_{d_try}'] = round(100 * alt, 3)
# required n with design effect
print('  n needed for +2%% ROI at d=1.80, 80%% power, one-sided 5%%: %d ; with design effect %.2f -> %d'
      % (np.ceil(n_roi(1.80, 1 / 1.80, 0.02)[0]), deff, np.ceil(n_roi(1.80, 1 / 1.80, 0.02)[0] * deff)))

# ---------- 4. CLV sample size ----------
print('\n' + '=' * 70)
print('4. SAMPLE SIZE FOR CLV (much cheaper than ROI)')


def n_prop(p0, p1, alpha=0.05, power=0.8):
    za, zb = stats.norm.ppf(1 - alpha), stats.norm.ppf(power)
    sp = np.sqrt((p0 * (1 - p0) + p1 * (1 - p1)) / 2)
    return (za + zb) ** 2 * 2 * sp ** 2 / (p1 - p0) ** 2


out['n_clv'] = {}
for beat in (0.52, 0.55, 0.58, 0.60):
    nn = n_prop(0.50, beat)
    out['n_clv'][f'beat_{beat}'] = int(np.ceil(nn))
    print('  detect beat-close rate %.0f%% vs 50%% (two-sided 5%%, 80%% power): n=%.0f' % (100 * beat, nn))
for sd_clv, delta in ((0.05, 0.01), (0.08, 0.01), (0.05, 0.02)):
    za, zb = stats.norm.ppf(0.975), stats.norm.ppf(0.8)
    nn = (za + zb) ** 2 * sd_clv ** 2 / delta ** 2
    out['n_clv'][f'mean_{delta}_sd{sd_clv}'] = int(np.ceil(nn))
    print('  detect mean CLV %.0fpp with per-bet sd %.0fpp: n=%.0f' % (100 * delta, 100 * sd_clv, nn))

# ---------- 5. Kelly + drawdown MC ----------
print('\n' + '=' * 70)
print('5. KELLY AND DRAWDOWN (Monte Carlo, 200k paths x 550 bets)')
rng = np.random.default_rng(20261111)


def kelly_stats(p, d, k, n_bets=550, paths=200000):
    b = d - 1
    f_full = (p * d - 1) / b
    f = max(f_full * k, 0)
    wins = rng.random((paths, n_bets)) < p
    pnl = np.where(wins, f * b, -f)          # fraction of bankroll per bet
    bank = np.cumprod(1 + pnl, axis=1)
    peak = np.maximum.accumulate(bank, axis=1)
    dd = (bank / peak - 1).min(axis=1)
    final = bank[:, -1]
    return f_full, f, dict(median_final=float(np.median(final)), p05_final=float(np.percentile(final, 5)),
                           p50_maxdd=float(np.median(dd)), p95_maxdd=float(np.percentile(dd, 5)),
                           ruin=float((bank.min(axis=1) < 0.5).mean()))


out['kelly'] = {}
for p, d, label in ((0.545, 1.9146, 'edge+2.5pp@1.9146'), (0.56, 1.80, 'edge+0.44pp@1.80'), (0.52, 1.9146, 'edge~0@1.9146')):
    for k, kname in ((1.0, 'full'), (0.5, 'half'), (0.25, 'quarter'), (0.0, 'flat-1%-ish')):
        f_full, f, s = kelly_stats(p, d, k)
        out['kelly'][f'{label}_{kname}'] = dict(f_full=round(100 * f_full, 3), f_used=round(100 * f, 3), **{kk: round(vv, 4) for kk, vv in s.items()})
        if kname in ('full', 'quarter'):
            print('  %-18s %-7s f*=%.2f%% f=%.2f%%  median x%.3f  p05 x%.3f  median maxDD %.1f%%  5%%-worst DD %.1f%%  P(drop>50%%) %.3f'
                  % (label, kname, 100 * f_full, 100 * f, s['median_final'], s['p05_final'], 100 * s['p50_maxdd'],
                     100 * s['p95_maxdd'], s['ruin']))

# flat staking comparison at 1 unit per bet on a 1000-unit bankroll
print('\n  Flat 1-unit staking, 1000-unit bankroll, 550 bets, p=0.545@1.9146:')
sims = np.where(rng.random((200000, 550)) < 0.545, 0.9146, -1.0)
final = 1000 + sims.sum(axis=1)
print('    median %.1f  p05 %.1f  p95 %.1f  P(loss) %.3f  maxDD(median) %.1f units'
      % (np.median(final), np.percentile(final, 5), np.percentile(final, 95), (final < 1000).mean(),
         np.median(1000 - np.minimum.accumulate(1000 + np.cumsum(sims, axis=1), axis=1)[:, -1] + 0)))
out['flat'] = dict(median=float(np.median(final)), p05=float(np.percentile(final, 5)), p95=float(np.percentile(final, 95)),
                   p_loss=float((final < 1000).mean()))

# ---------- 6. calibration tolerance ----------
print('\n' + '=' * 70)
print('6. CALIBRATION / BRIER vs BOOK, observed')
tab = {
    'NBA totals (nba-multi)': (0.25896489158889385, 0.24995854618890628, 15.0057, 14.5068),
    'NBA spreads': (0.2690417383666285, 0.25022936580205435, 11.2732, 10.6196),
    'NBA h2h': (0.22829526288385016, 0.21435866500150208, None, None),
    'MLB fg_open all quotes': (0.2499, None, None, None),
    'NHL fg_open all quotes': (0.2508, None, None, None),
    'NFL fg_open all quotes': (0.2498, None, None, None),
    'CBB fg_open all quotes': (0.2499, None, None, None),
    'CFB fg_open all quotes': (0.2497, None, None, None),
}
for k, v in tab.items():
    print('  %-26s Brier model %.4f  book %s  MAE model %s  book %s' % (k, v[0], v[1], v[2], v[3]))
print('  reference: Brier of a 50/50 coin flip = 0.2500')
out['brier'] = {k: [float(x) if x is not None else None for x in v] for k, v in tab.items()}

json.dump(out, open(r'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\edge_math.json', 'w'), indent=1)
print('\nwrote edge_math.json')
