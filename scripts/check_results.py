"""Compare the numbers produced by the pipeline with the numbers reported in the thesis.
Exit code 1 if any check fails."""
import json, sys

def load(f): return json.load(open(f"data/{f}"))
B, P1, P2, C = load("build_stats.json"), load("part1.json"), load("part2.json"), load("course_extra.json")
b, sw, pl, a, rb = P1["basic"], P1["small_world"], P1["powerlaw"], P2["assortativity"], P2["robustness"]

# (description, value produced now, value in the thesis, tolerance)
CHECKS = [
    ("Commits after cleaning",                 B["commits_after_filter"], 98790, 0),
    ("People removed as UTC+0",               B["unknown_region"],        634,   0),
    ("Nodes / edges (full network)",          (B["nodes"], B["edges"]),   (3060, 33693), 0),
    ("Giant component nodes",                 b["giant_n"],               2842,  0),
    ("Giant component edges",                 b["giant_m"],               33681, 0),
    ("Diameter / radius",                     (b["diameter"], b["radius"]), (8, 5), 0),
    ("Average path length L",                 b["avg_path_length"],       3.724, 0.001),
    ("Average clustering C",                  b["avg_clustering"],        0.727, 0.001),
    ("Transitivity (global clustering)",      b["transitivity"],          0.530, 0.001),
    ("Degree assortativity",                  b["degree_assortativity"],  -0.205, 0.001),
    ("Max degree",                            b["max_degree"],            640,   0),
    ("Small-world sigma vs ER",               sw["sigma_er"],             64.9,  0.1),
    ("Small-world sigma vs configuration",    sw["sigma_cfg"],            1.43,  0.01),
    ("Power-law beta / x_min / tail",         (round(pl["alpha"], 3), pl["xmin"], pl["tail_n"]), (1.683, 4, 1672), 0),
    ("APAC among top 27 by degree",           P1["top1pct_degree_region"]["APAC"], 22, 0),
    ("APAC among top 100 brokers",            P1["top100_betweenness_region"]["APAC"], 48, 0),
    ("Assortativity by region r",             a["r_observed"],            0.0453, 0.0001),
    ("Permutation z (global / within repo)",  (round(a["z_global"], 1), round(a["z_repo"], 1)), (14.6, 5.6), 0),
    ("Giant after removing 10 brokers",       rb["after10_betweenness"],  0.859, 0.001),
    ("Giant after removing 10 random",        rb["after10_random"],       0.996, 0.001),
    ("Giant after removing 60 brokers",       rb["after60_betweenness"],  0.355, 0.001),
    ("Diffusion mean steps (Am/EMEA/APAC)",   tuple(P2["diffusion"]["mean_steps"][r] for r in ("Americas", "EMEA", "APAC")), (7.73, 7.49, 7.34), 0),
    ("Freeman centralization (degree)",       C["deg_centralization"],    0.217, 0.001),
    ("Freeman centralization (betweenness)",  C["btw_centralization"],    0.229, 0.001),
]

def ok(v, t, tol):
    if isinstance(t, tuple): return tuple(v) == t
    return abs(v - t) <= tol if tol else v == t

fails = 0
print(f"{'check':42s} {'now':>22s} {'thesis':>22s}")
for name, v, t, tol in CHECKS:
    good = ok(v, t, tol); fails += not good
    fv = f"{v:.4g}" if isinstance(v, float) else str(v)
    print(f"{'PASS' if good else 'FAIL'}  {name:36s} {fv:>22s} {str(t):>22s}")
print(f"\n{len(CHECKS) - fails}/{len(CHECKS)} checks match the thesis")
sys.exit(1 if fails else 0)
