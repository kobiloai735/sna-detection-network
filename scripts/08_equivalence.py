"""Equivalence test (TOST) for hypothesis 4: does the reach of a cascade depend on its source region?

Input: data/diffusion_runs.json (300 Independent Cascade runs per source region, written by 04_part2_models.py).
For every target region and every pair of source regions, two one-sided Welch t-tests check whether the
difference in mean reach lies inside (-margin, +margin). Equivalence is declared only if all 9 comparisons
pass (intersection-union test, so no multiplicity correction is needed).

The margin of 5 percentage points was set after the descriptive analysis in the thesis, not pre-registered.
We therefore also report the smallest margin at which equivalence would hold (the largest absolute bound of
the 90% confidence intervals), so the reader can judge any other margin.
"""
import itertools, json
import numpy as np
from scipy import stats

MARGIN, ALPHA = 0.05, 0.05
D = json.load(open("data/diffusion_runs.json"))
REG = D["regions"]; runs = {s: np.array(D["runs"][s]) for s in REG}  # runs[source][run, target]

rows = []
for j, tgt in enumerate(REG):
    for a, b in itertools.combinations(REG, 2):
        x, y = runs[a][:, j], runs[b][:, j]
        diff = x.mean() - y.mean()
        va, vb = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)
        se = np.sqrt(va + vb)
        df = (va + vb) ** 2 / (va ** 2 / (len(x) - 1) + vb ** 2 / (len(y) - 1))
        p_low = 1 - stats.t.cdf((diff + MARGIN) / se, df)   # H0: diff <= -margin
        p_high = stats.t.cdf((diff - MARGIN) / se, df)      # H0: diff >= +margin
        tq = stats.t.ppf(1 - ALPHA, df)
        rows.append(dict(target=tgt, a=a, b=b, mean_a=x.mean(), mean_b=y.mean(), diff=diff,
                         ci90=(diff - tq * se, diff + tq * se), p_tost=max(p_low, p_high)))

print(f"TOST, margin = ±{MARGIN*100:.0f} percentage points, alpha = {ALPHA}, n = {len(runs[REG[0]])} runs per source")
print(f"{'target':<9}{'source A vs B':<20}{'mean A':>8}{'mean B':>8}{'diff (pp)':>11}{'90% CI (pp)':>20}{'p_TOST':>11}")
for r in rows:
    lo, hi = r["ci90"]
    print(f"{r['target']:<9}{r['a'] + ' vs ' + r['b']:<20}{r['mean_a']:>8.3f}{r['mean_b']:>8.3f}{r['diff']*100:>11.2f}"
          f"{f'[{lo*100:.2f}, {hi*100:.2f}]':>20}{r['p_tost']:>11.2e}")
max_p = max(r["p_tost"] for r in rows)
max_abs_diff = max(abs(r["diff"]) for r in rows)
min_margin = max(max(abs(r["ci90"][0]), abs(r["ci90"][1])) for r in rows)
print(f"\nlargest |difference| = {max_abs_diff*100:.2f} pp; largest p_TOST = {max_p:.2e}")
print(f"equivalence at ±{MARGIN*100:.0f} pp: {'YES' if max_p < ALPHA else 'NO'} (all 9 comparisons)")
print(f"smallest margin at which equivalence holds: ±{min_margin*100:.2f} pp")
json.dump(dict(margin=MARGIN, alpha=ALPHA, n_runs=len(runs[REG[0]]), max_p=max_p, max_abs_diff=max_abs_diff,
               min_equivalence_margin=min_margin, equivalent=bool(max_p < ALPHA),
               comparisons=[{**r, "ci90": list(r["ci90"])} for r in rows]),
          open("data/equivalence.json", "w"), indent=1, default=float)
