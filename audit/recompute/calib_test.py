import pandas as pd, numpy as np, json
from pathlib import Path
from scipy.special import expit, logit
R = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
fms = {
 'mlb': R/'staging/mlb_pipeline/out/frozen_model.json',
 'nhl': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/frozen_model.json',
 'nfl': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/frozen_model.json',
 'cbb': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/frozen_model.json',
 'cfb': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/frozen_model.json',
}
preds = {
 'mlb': R/'staging/mlb_pipeline/out/backtest_predictions.csv',
 'nhl': R/'staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z/backtest_predictions.csv',
 'nfl': R/'staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z/backtest_predictions.csv',
 'cbb': R/'staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/backtest_predictions.csv',
 'cfb': R/'staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z/backtest_predictions.csv',
}
for sp, fp in fms.items():
    fm = json.loads(fp.read_text(encoding='utf-8-sig'))
    print('='*100); print(sp.upper())
    fams = fm.get('families', {})
    if fp.name == 'frozen_model.json' and not fams:
        fams = {'?': fm}
    for fname, fv in fams.items():
        cal = fv.get('calibration', {})
        print('  %-10s cal_params=%s names=%s dev_rows=%s dev_days=%s logloss=%s' % (
            fname, np.round(cal.get('parameters', []), 4) if cal.get('parameters') is not None else None,
            cal.get('names'), cal.get('development_nonpush_rows'), cal.get('development_days'),
            round(cal.get('development_logloss_penalized', 0), 4) if cal.get('development_logloss_penalized') else None))
    # test: does p_over depend on market only?
    df = pd.read_csv(preds[sp], low_memory=False)
    df['io']=1/df['over_decimal']; df['iu']=1/df['under_decimal']; df['qm']=df['io']/(df['io']+df['iu'])
    for fname in list(fams.keys())[:2]:
        cal = fams[fname].get('calibration', {})
        par = cal.get('parameters')
        if par is None or len(par)!=3: continue
        w,a,b = par
        s = df[df['family']==fname]
        if len(s)==0: continue
        # implied model conditional prob from p_over: qcal = p_over/(1-p_push)
        qcal = s['p_over']/(1-s['p_push'])
        pred = expit(a + b*logit(np.clip(s['qm'],1e-7,1-1e-7)))
        print('  %s: p_over/(1-pp) vs expit(a+b*logit(qm)) [w=%.3f a=%.3f b=%.3f]: max|diff|=%.5f mean|diff|=%.5f' % (
            fname, w, a, b, np.nanmax(np.abs(qcal-pred)), np.nanmean(np.abs(qcal-pred))))
        # correlation of qcal with line and mean
        print('     corr(qcal,line)=%+.4f corr(qcal,mean)=%+.4f' % (qcal.corr(s['line']), qcal.corr(s['mean_count_model'])))
