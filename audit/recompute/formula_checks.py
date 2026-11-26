"""Synthetic formula checks: NB push mass, un-conditioning, EV with push, continuity correction,
de-vig, breakeven, and the live-layer conditional-vs-unconditional EV bias at integer lines.
Read-only. Writes audit/recompute/formula_checks.json."""
import json, math
from pathlib import Path
import numpy as np
from scipy.stats import nbinom, norm

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute"

def count_probabilities(mu, alpha, line, minimum=0):
    r = 1 / alpha; p = r / (r + mu)
    over = nbinom.sf(np.floor(line), r, p)
    under = nbinom.cdf(np.ceil(line) - 1, r, p)
    integer = np.isclose(line, np.round(line), atol=1e-10, rtol=0)
    push = np.where(integer, nbinom.pmf(np.round(line), r, p), 0.)
    if minimum:
        p0 = nbinom.pmf(0, r, p); Z = np.maximum(1 - p0, 1e-12)
        over = over / Z
        under = np.maximum(under - p0, 0) / Z
        push = np.where(integer & (line >= 1), push / Z, 0.)
    return np.clip(over, 0, 1), np.clip(under, 0, 1), np.clip(push, 0, 1)

def p_over_norm(mu, line, sd):
    line = np.asarray(line, float); mu = np.asarray(mu, float)
    integ = np.isclose(line, np.round(line))
    po = 1 - norm.cdf(line + 0.5 * integ, mu, sd)
    pu = norm.cdf(line - 0.5 * integ, mu, sd)
    return po / (po + pu), po, pu

out = {}
# 1. NB discrete probabilities normalise, integer vs half line
for mu, alpha, minimum in [(6.0, 0.20, 0), (6.0, 0.20, 1), (220.0, 0.02, 0), (224.0, 0.02, 0)]:
    for line in [5.5, 6.0, 6.5, 220.0, 220.5]:
        po, pu, pp = count_probabilities(np.array([mu]), alpha, np.array([line]), minimum)
        out.setdefault("nb_normalisation", []).append(dict(mu=mu, alpha=alpha, minimum=minimum, line=line,
            over=float(po[0]), under=float(pu[0]), push=float(pp[0]),
            total=float(po[0] + pu[0] + pp[0]), abs_err=abs(float(po[0] + pu[0] + pp[0]) - 1)))
# 2. staging un-conditioning: qcal = P(win|no push) -> po = qcal*(1-pp) equals unconditional P(win)
mu, alpha, line = 6.0, 0.2, 6.0
po, pu, pp = count_probabilities(np.array([mu]), alpha, np.array([line]), 0)
q_cond = po[0] / (po[0] + pu[0])
po_uncond = q_cond * (1 - pp[0])
out["unconditioning"] = dict(line=line, p_over_unconditional=float(po[0]), p_over_conditional=float(q_cond),
                             push=float(pp[0]), recovered=float(po_uncond), abs_err=abs(float(po[0]) - float(po_uncond)))
# 3. EV with push: correct vs conditional-used-as-unconditional
dec = 1.80
true_ev = po[0] * (dec - 1) - pu[0]
used_ev = q_cond * dec - 1
out["ev_push_example"] = dict(line=line, decimal=dec, p_push=float(pp[0]), true_ev=float(true_ev),
                              conditional_ev_formula=float(used_ev), overstatement=float(used_ev - true_ev),
                              ratio=float(used_ev / true_ev) if true_ev else None)
# 4. normal continuity correction vs exact discrete normal comparison (integer outcome)
mu, sd, L = 224.0, 18.6, 220.0
p_disc_over = norm.sf(L + 0.5, mu, sd); p_disc_under = norm.cdf(L - 0.5, mu, sd)
p_cond, po, pu = p_over_norm(np.array([mu]), np.array([L]), sd)
out["continuity"] = dict(mu=mu, sd=sd, line=L, p_win_over=float(p_disc_over), p_win_under=float(p_disc_under),
                         p_push=float(1 - p_disc_over - p_disc_under),
                         conditional_from_code=float(p_cond[0]),
                         conditional_check=float(p_disc_over / (p_disc_over + p_disc_under)),
                         abs_err=abs(float(p_cond[0]) - float(p_disc_over / (p_disc_over + p_disc_under))))
# half line: no push mass, conditional == unconditional
p_cond_h, po_h, pu_h = p_over_norm(np.array([mu]), np.array([L + 0.5]), sd)
out["half_line"] = dict(p_cond=float(p_cond_h[0]), p_over=float(po_h[0]), p_push=float(1 - po_h[0] - pu_h[0]))
# 5. de-vig & breakeven
def dec(a): return 1 + a / 100 if a > 0 else 1 + 100 / abs(a)
for a, b in [(-110, -110), (-135, 114), (-122, 102), (100, -120)]:
    ia, ib = 1 / dec(a), 1 / dec(b)
    fair = ia / (ia + ib)
    out.setdefault("devig", []).append(dict(a=a, b=b, dec_a=dec(a), dec_b=dec(b), overround=ia + ib, fair_a=fair,
        breakeven_a_minus=(-a) / (-a + 100) if a < 0 else 100 / (a + 100),
        breakeven_from_dec=1 / dec(a), diff=abs(fair - 1 / dec(a)) if a == b else None))
# 6. live send-filter EV bias vs push at integer lines, using the registered NHL sd/model spread
for L, mu_m, sd in [(6.0, 6.3, 2.3424), (5.0, 5.3, 2.3424), (220.0, 222.0, 18.6225)]:
    integ = np.isclose(L, np.round(L))
    po = 1 - norm.cdf(L + 0.5 * integ, mu_m, sd); pu = norm.cdf(L - 0.5 * integ, mu_m, sd)
    pp = 1 - po - pu
    cond = po / (po + pu)
    for decv in (1.80, 1.9091):
        ev_used = cond * decv - 1
        ev_true = po * (decv - 1) - pu
        out.setdefault("live_ev_bias", []).append(dict(line=L, mu=mu_m, sd=sd, decimal=decv, p_push=float(pp),
            p_over=float(po), p_cond=float(cond), ev_used=float(ev_used), ev_true=float(ev_true),
            overstatement=float(ev_used - ev_true), passes_1pct_used=bool(ev_used >= .01),
            passes_1pct_true=bool(ev_true >= .01)))
# 7. isotonic artifacts: check the shipped calibrators are monotone on [0,60] and report the tail support steps
try:
    import joblib
    for name, path, node in [("nhl", ROOT / "nhl_daily/registry/nhl-totals-20261013011617.joblib", ("iso",)),
                             ("nba", ROOT / "nba_daily/registry/nba-multi-20261013160327.joblib", ("cal", "totals", "iso"))]:
        art = joblib.load(path)
        for k in node: art = art[k]
        grid = np.linspace(0, 60, 60001); p = art.predict(grid)
        x = np.asarray(art.X_thresholds_, float); y = np.asarray(art.y_thresholds_, float)
        out.setdefault("isotonic", {})[name] = dict(n_thresholds=int(len(x)), min=float(p.min()), max=float(p.max()),
            monotone=bool(np.all(np.diff(p) >= -1e-12)),
            tail_thresholds=[float(v) for v in x[-6:]], tail_values=[float(v) for v in y[-6:]],
            y_at=[float(v) for v in y[:12]],
            x_at=[float(v) for v in x[:12]])
except Exception as e:
    out["isotonic_error"] = repr(e)
(OUT / "formula_checks.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
