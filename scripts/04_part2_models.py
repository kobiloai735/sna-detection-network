"""Step 4 – Part 2 (forward thinking): homophily tests, DC-SBM mixing model, robustness ("bus factor"),
Independent-Cascade diffusion.  Output: fig/f8..f12, data/part2.json
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, random, collections
import numpy as np, pandas as pd, networkx as nx
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

rng = np.random.default_rng(11); random.seed(11)
REG = ["Americas", "EMEA", "APAC"]
COL = {"Americas": "#2a78d6", "APAC": "#eb6834", "EMEA": "#1baf7a"}
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "savefig.dpi": 160})
R = {}
G = nx.read_graphml("data/graph.graphml")
H = G.subgraph(max(nx.connected_components(G), key=len)).copy()
nodes = list(H); idx = {v: i for i, v in enumerate(nodes)}
reg = np.array([REG.index(H.nodes[v]["region"]) for v in nodes])
repo = np.array([H.nodes[v]["main_repo"] for v in nodes])
E = np.array([(idx[u], idx[v]) for u, v in H.edges()])
deg = np.array([H.degree(v) for v in nodes]); m = len(E)

# ---------------- A. assortativity (Newman r) + permutation tests ----------------
def newman_r(lab):
    k = len(REG); e = np.zeros((k, k))
    np.add.at(e, (lab[E[:, 0]], lab[E[:, 1]]), 1); e = (e + e.T) / (2 * m)
    a = e.sum(1); return (np.trace(e) - a @ a) / (1 - a @ a)
r_obs = newman_r(reg)
null_global = np.array([newman_r(rng.permutation(reg)) for _ in range(1000)])
def shuffle_within(lab, strata):
    out = lab.copy()
    for s in np.unique(strata):
        ii = np.where(strata == s)[0]; out[ii] = rng.permutation(lab[ii])
    return out
null_repo = np.array([newman_r(shuffle_within(reg, repo)) for _ in range(1000)])
R["assortativity"] = dict(
    r_observed=r_obs, null_global_mean=null_global.mean(), null_global_sd=null_global.std(),
    z_global=(r_obs - null_global.mean()) / null_global.std(),
    p_global=(np.sum(null_global >= r_obs) + 1) / 1001,
    null_repo_mean=null_repo.mean(), null_repo_sd=null_repo.std(),
    z_repo=(r_obs - null_repo.mean()) / null_repo.std(),
    p_repo=(np.sum(null_repo >= r_obs) + 1) / 1001,
    networkx_check=nx.attribute_assortativity_coefficient(H, "region"))

# per-repository assortativity (edges whose both ends have that main repo)
per_repo = {}
for rp in np.unique(repo):
    sub = H.subgraph([v for v in nodes if H.nodes[v]["main_repo"] == rp])
    if sub.number_of_edges() > 100:
        per_repo[rp] = dict(n=sub.number_of_nodes(), m=sub.number_of_edges(),
                            r=nx.attribute_assortativity_coefficient(sub, "region"))
R["assortativity_per_repo"] = per_repo

# ---------------- B. Coleman homophily index & E-I index per region ----------------
col = {}
for k, r in enumerate(REG):
    ends = np.concatenate([E[reg[E[:, 0]] == k, 1], E[reg[E[:, 1]] == k, 0]])  # partner of each tie-end
    s = np.mean(reg[ends] == k)                       # share of ties that stay inside the region
    w = deg[reg == k].sum() / deg.sum()               # expected share under random mixing (degree-weighted)
    col[r] = dict(in_share=s, expected=w, coleman=(s - w) / (1 - w) if s >= w else (s - w) / w,
                  EI=(np.sum(reg[ends] != k) - np.sum(reg[ends] == k)) / len(ends),
                  population_share=np.mean(reg == k))
R["coleman"] = col

# ---------------- C. Degree-corrected SBM: ω_rs  (obs / expected edges between blocks) ----------------
# P(u~v) ≈ θ_u θ_v ω_{g(u)g(v)} ;  MLE: ω_rs ∝ m_rs / (κ_r κ_s), κ_r = sum of degrees in block r.
# Normalised so that ω_rs = 1  <=>  ties between r and s are exactly as frequent as random mixing predicts.
k = len(REG); mrs = np.zeros((k, k)); np.add.at(mrs, (reg[E[:, 0]], reg[E[:, 1]]), 1); mrs = mrs + mrs.T
kappa = np.array([deg[reg == i].sum() for i in range(k)])
omega = mrs * (2 * m) / np.outer(kappa, kappa)       # diagonal counts each internal edge twice -> consistent
R["dcsbm_omega"] = pd.DataFrame(omega, index=REG, columns=REG).round(3).to_dict()
# plain SBM densities p_rs (for the slide formula)
nr = np.array([(reg == i).sum() for i in range(k)])
p = np.zeros((k, k))
for i in range(k):
    for j in range(k):
        p[i, j] = (mrs[i, j] / 2) / (nr[i] * (nr[i] - 1) / 2) if i == j else mrs[i, j] / (nr[i] * nr[j])
R["sbm_p"] = pd.DataFrame(p, index=REG, columns=REG).to_dict()

# within-repo DC-SBM (controls for "which project you work on")
om_repo = np.zeros((k, k)); mrs_r = np.zeros((k, k)); exp_r = np.zeros((k, k))
for rp in np.unique(repo):
    ii = set(np.where(repo == rp)[0])
    Er = np.array([e for e in E if e[0] in ii and e[1] in ii])
    if len(Er) == 0: continue
    mm = np.zeros((k, k)); np.add.at(mm, (reg[Er[:, 0]], reg[Er[:, 1]]), 1); mm = mm + mm.T
    d_in = collections.Counter();
    for a, b in Er: d_in[a] += 1; d_in[b] += 1
    kap = np.zeros(k)
    for v, d in d_in.items(): kap[reg[v]] += d
    mrs_r += mm; exp_r += np.outer(kap, kap) / (2 * len(Er))
omega_within = mrs_r / exp_r
R["dcsbm_omega_within_repo"] = pd.DataFrame(omega_within, index=REG, columns=REG).round(3).to_dict()

# ---------------- D. robustness / "bus factor" ----------------
def giant_curve(order, K=60):
    g = H.copy(); out = [1.0]
    for i in range(K):
        g.remove_node(order[i])
        out.append(len(max(nx.connected_components(g), key=len)) / H.number_of_nodes())
    return out
by_deg = sorted(H, key=lambda v: -H.degree(v))
btw = pd.read_csv("data/centrality.csv", index_col=0)["betweenness"]
by_btw = list(btw.sort_values(ascending=False).index)
rand_curves = np.array([giant_curve(random.sample(nodes, 60)) for _ in range(20)])
cd, cbt, cr = giant_curve(by_deg), giant_curve(by_btw), rand_curves.mean(0)
R["robustness"] = dict(after10_degree=cd[10], after10_betweenness=cbt[10], after10_random=cr[10],
                       after30_degree=cd[30], after30_betweenness=cbt[30], after60_betweenness=cbt[60],
                       after60_degree=cd[60], after60_random=cr[60],
                       top10_btw_regions=collections.Counter(H.nodes[v]["region"] for v in by_btw[:10]))
# community splitting: how many components with ≥50 nodes after removing top-10 betweenness
g10 = H.copy(); g10.remove_nodes_from(by_btw[:10])
R["robustness"]["components_ge50_after10btw"] = sorted([len(c) for c in nx.connected_components(g10)
                                                         if len(c) >= 50], reverse=True)

# ---------------- E. Independent Cascade diffusion ----------------
# P(u activates v) = 1 - (1-q)^{w_uv}   (each shared file is an independent chance to pass knowledge)
beta = 0.02
nbr = {idx[v]: [(idx[u], 1 - (1 - beta) ** d["weight"]) for u, d in H[v].items()] for v in nodes}
def cascade(seeds):
    active = set(seeds); frontier = list(seeds); steps = 0
    while frontier:
        nxt = []
        for u in frontier:
            for v, pv in nbr[u]:
                if v not in active and rng.random() < pv:
                    active.add(v); nxt.append(v)
        frontier = nxt; steps += bool(nxt)
    a = np.array(sorted(active))
    return [np.mean(np.isin(np.where(reg == j)[0], a)) for j in range(k)], steps
diff = np.zeros((k, k)); steps = np.zeros(k); RUNS = 300
runs = {}  # per-run reach, kept for the equivalence test (scripts/08_equivalence.py)
for i in range(k):
    cand = np.where(reg == i)[0]; runs[REG[i]] = []
    for _ in range(RUNS):
        frac, st = cascade(rng.choice(cand, 5, replace=False)); diff[i] += frac; steps[i] += st
        runs[REG[i]].append([float(x) for x in frac])
json.dump(dict(regions=list(REG), beta=beta, seeds=5, runs=runs), open("data/diffusion_runs.json", "w"))
diff /= RUNS; steps /= RUNS
R["diffusion"] = dict(beta=beta, runs=RUNS, seeds=5, reach=pd.DataFrame(diff, index=REG, columns=REG)
                      .round(3).to_dict(), mean_steps=dict(zip(REG, steps.round(2))))

# ======================= FIGURES =======================
# F8 permutation tests
fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
for a, null, t in [(ax[0], null_global, "Null 1: shuffle regions across the whole network"),
                   (ax[1], null_repo, "Null 2: shuffle regions only inside each project")]:
    a.hist(null, bins=40, color="#b8b7b0", edgecolor=SURF, linewidth=1)
    a.axvline(r_obs, color="#eb6834", lw=2.5)
    a.annotate(f"observed r = {r_obs:.3f}", (r_obs, a.get_ylim()[1] * 0.9), xytext=(-8, 0),
               textcoords="offset points", ha="right", color=INK)
    a.set_title(t, loc="left", fontsize=11, color=INK); a.set_xlabel("Assortativity r under the null")
    a.grid(axis="y", color=GRID); a.set_axisbelow(True)
ax[0].set_ylabel("Count (1,000 shuffles)")
plt.tight_layout(); plt.savefig("fig/f8_permutation.png"); plt.close()

# F9 DC-SBM ω heatmaps (diverging around 1, log scale)
from matplotlib.colors import LinearSegmentedColormap, LogNorm
cmap = LinearSegmentedColormap.from_list("div", ["#2a78d6", "#f0efec", "#eb6834"])
fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
for a, om, t in [(ax[0], omega, "Whole network"), (ax[1], omega_within, "Inside each project (controlled)")]:
    im = a.imshow(om, cmap=cmap, norm=LogNorm(vmin=0.5, vmax=2))
    for i in range(k):
        for j in range(k):
            a.text(j, i, f"{om[i, j]:.2f}", ha="center", va="center", color=INK, fontsize=13)
    a.set_xticks(range(k), REG); a.set_yticks(range(k), REG)
    a.set_title(t, loc="left", fontsize=11, color=INK)
    for s in a.spines.values(): s.set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.8, ticks=[0.5, 0.75, 1, 1.5, 2])
cb.ax.set_yticklabels(["0.5×", "0.75×", "1× (random)", "1.5×", "2×"])
from matplotlib.ticker import NullFormatter; cb.ax.yaxis.set_minor_formatter(NullFormatter())
fig.suptitle("ω = observed ties ÷ ties expected by random mixing (degree-corrected SBM)",
             x=0.02, ha="left", fontsize=11, color=INK)
plt.savefig("fig/f9_dcsbm.png", bbox_inches="tight"); plt.close()

# F10 robustness
fig, ax = plt.subplots(figsize=(8, 4.2)); x = np.arange(61)
ax.plot(x, cr, color="#8c8b85", lw=2, label="Random people leave")
ax.plot(x, cd, color="#2a78d6", lw=2, label="Highest-degree leave")
ax.plot(x, cbt, color="#eb6834", lw=2, label="Highest-betweenness (brokers) leave")
ax.set_xlabel("People removed"); ax.set_ylabel("Share of people still in giant component")
ax.set_ylim(0, 1.03); ax.grid(color=GRID); ax.legend(frameon=False)
ax.set_title("“Bus factor”: how many departures break the community?", loc="left", fontsize=11, color=INK)
plt.tight_layout(); plt.savefig("fig/f10_robustness.png"); plt.close()

# F11 diffusion
fig, ax = plt.subplots(figsize=(8, 4)); w = 0.26; xs = np.arange(k)
for j, r in enumerate(REG):
    b = ax.bar(xs + (j - 1) * w, diff[:, j], w - 0.03, color=COL[r], label=f"reached in {r}")
    ax.bar_label(b, fmt="%.0f%%", labels=[f"{v:.0%}" for v in diff[:, j]], fontsize=8, padding=2, color=INK)
ax.set_xticks(xs, [f"Idea starts in\n{r}" for r in REG]); ax.set_ylabel("Share of region reached")
ax.set_ylim(0, max(0.05, diff.max() * 1.25)); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
ax.set_title(f"Independent Cascade (q={beta}, 5 seeds, {RUNS} runs)", loc="left", fontsize=11, color=INK)
plt.tight_layout(); plt.savefig("fig/f11_diffusion.png"); plt.close()

json.dump(R, open("data/part2.json", "w"), indent=1, default=lambda o: float(o) if np.isscalar(o) else str(o))
print(json.dumps(R, indent=1, default=lambda o: float(o) if np.isscalar(o) else str(o)))
