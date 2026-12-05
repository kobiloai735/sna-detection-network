"""Step 3 – Part 1 (sections 1a–1h): basic properties, small-world, centrality, degree distribution,
visualisations.  Output: fig/*.png, data/part1.json, data/centrality.csv
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, random, collections, itertools
import numpy as np, pandas as pd, networkx as nx, powerlaw
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

random.seed(7); np.random.seed(7)
REG = ["Americas", "EMEA", "APAC"]
COL = {"Americas": "#2a78d6", "APAC": "#eb6834", "EMEA": "#1baf7a"}   # validated all-pairs slots 1-3
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "savefig.dpi": 160})
R = {}

G = nx.read_graphml("data/graph.graphml")
reg = nx.get_node_attributes(G, "region")
comps = sorted(nx.connected_components(G), key=len, reverse=True)
H = G.subgraph(comps[0]).copy()                   # giant component – analysed throughout

# ---------- 1b/1c: node & edge counts by colour ----------
def counts(g):
    nodes = collections.Counter(reg[n] for n in g)
    e = collections.Counter(tuple(sorted((reg[u], reg[v]), key=REG.index)) for u, v in g.edges())
    return {k: nodes.get(k, 0) for k in REG}, {f"{a}-{b}": e.get((a, b), 0)
                                                for a, b in itertools.combinations_with_replacement(REG, 2)}
R["nodes_full"], R["edges_full"] = counts(G)
R["nodes_giant"], R["edges_giant"] = counts(H)

# ---------- 1d: basic properties ----------
R["basic"] = dict(
    directed=G.is_directed(), multigraph=G.is_multigraph(), weighted=True,
    n_full=G.number_of_nodes(), m_full=G.number_of_edges(), n_components=len(comps),
    n_isolated=sum(len(c) == 1 for c in comps), giant_n=H.number_of_nodes(), giant_m=H.number_of_edges(),
    giant_share=H.number_of_nodes() / G.number_of_nodes(), second_comp=len(comps[1]),
    density=nx.density(H), avg_degree=2 * H.number_of_edges() / H.number_of_nodes(),
    median_degree=float(np.median([d for _, d in H.degree()])), max_degree=max(d for _, d in H.degree()),
    avg_clustering=nx.average_clustering(H), transitivity=nx.transitivity(H),
    degree_assortativity=nx.degree_assortativity_coefficient(H),
    total_weight=int(sum(w for *_, w in H.edges(data="weight"))),
    multi_repo_people=sum(1 for n in H if int(H.nodes[n]["n_repos"]) > 1))
# ONE all-pairs BFS pass gives eccentricity (diameter/radius), the distance histogram, the average
# path length and closeness (same values as the separate networkx calls, ~5x less work)
print("  all-pairs shortest paths (one pass over 2,842 sources)...", flush=True)
dist_hist, ecc, closeness = collections.Counter(), {}, {}
for s, d in nx.all_pairs_shortest_path_length(H):
    dist_hist.update(d.values()); ecc[s] = max(d.values())
    closeness[s] = (len(d) - 1) / sum(d.values())          # = nx.closeness_centrality on a connected graph
dist_hist.pop(0, None)
R["basic"]["diameter"], R["basic"]["radius"] = max(ecc.values()), min(ecc.values())
_n = H.number_of_nodes()
R["basic"]["avg_path_length"] = sum(k * v for k, v in dist_hist.items()) / (_n * (_n - 1))
R["path_length_hist"] = dict(sorted(dist_hist.items()))

# ---------- 1f: small world: compare to ER G(n,m) and degree-preserving rewired graphs ----------
def L_C(g, k=400):
    g = g.subgraph(max(nx.connected_components(g), key=len))
    src = random.sample(list(g), min(k, len(g)))
    tot = cnt = 0
    for s in src:
        d = nx.single_source_shortest_path_length(g, s); tot += sum(d.values()); cnt += len(d) - 1
    return tot / cnt, nx.average_clustering(g), nx.transitivity(g)
n, m = H.number_of_nodes(), H.number_of_edges()
print("  small world: 5 random G(n,m) + 5 degree-preserving graphs...", flush=True)
er = [L_C(nx.gnm_random_graph(n, m, seed=s)) for s in range(5)]
cfg = []
for s in range(5):
    Rg = nx.Graph(H); nx.double_edge_swap(Rg, nswap=5 * m, max_tries=100 * m, seed=s); cfg.append(L_C(Rg))
L, C = R["basic"]["avg_path_length"], R["basic"]["avg_clustering"]
Ler, Cer = np.mean([x[0] for x in er]), np.mean([x[1] for x in er])
Lcf, Ccf = np.mean([x[0] for x in cfg]), np.mean([x[1] for x in cfg])
R["small_world"] = dict(L=L, C=C, L_er=Ler, C_er=Cer, L_cfg=Lcf, C_cfg=Ccf,
                        sigma_er=(C / Cer) / (L / Ler), sigma_cfg=(C / Ccf) / (L / Lcf),
                        lnN_over_lnk=np.log(n) / np.log(2 * m / n))

# ---------- 1g: centrality ----------
cent = pd.DataFrame(index=list(H))
cent["label"] = [H.nodes[v]["label"] for v in H]; cent["region"] = [reg[v] for v in H]
cent["repo"] = [H.nodes[v]["main_repo"] for v in H]
cent["degree"] = pd.Series(dict(H.degree()))
cent["strength"] = pd.Series(dict(H.degree(weight="weight")))
cent["degree_c"] = pd.Series(nx.degree_centrality(H))
print("  betweenness (exact, Brandes)...", flush=True)
cent["betweenness"] = pd.Series(nx.betweenness_centrality(H))
cent["closeness"] = pd.Series(closeness)
cent["eigenvector"] = pd.Series(nx.eigenvector_centrality_numpy(H))
cent["pagerank"] = pd.Series(nx.pagerank(H, weight="weight"))
cent["core"] = pd.Series(nx.core_number(H))
cent.to_csv("data/centrality.csv")
M = ["degree_c", "betweenness", "closeness", "eigenvector", "pagerank"]
R["centrality_top"] = {k: cent.sort_values(k, ascending=False).head(10)[["label", "region", "repo"] + M]
                       .round(4).to_dict("records") for k in M}
R["centrality_spearman"] = cent[M].corr("spearman").round(3).to_dict()
R["centrality_by_region_mean"] = cent.groupby("region")[M + ["degree"]].mean().round(5).to_dict()
R["centrality_by_region_median_degree"] = cent.groupby("region")["degree"].median().to_dict()
top100 = cent.sort_values("betweenness", ascending=False).head(100)
R["top100_betweenness_region"] = top100["region"].value_counts().to_dict()
# top 1% by degree. Positions 27 and 28 are tied at degree 265 (Pete Bryan, Americas; Jayesh Prajapati,
# APAC): ties are broken by betweenness, with a stable sort, so the result is the same on every platform.
_top = cent.sort_values(["degree", "betweenness"], ascending=False, kind="mergesort")
R["top1pct_degree_region"] = _top.head(27)["region"].value_counts().to_dict()
R["top1pct_tie_at_cutoff"] = dict(degree=int(_top["degree"].iloc[26]), n_tied=int((cent["degree"] == _top["degree"].iloc[26]).sum()),
                                  apac_if_tie_included=int((cent[cent["degree"] >= _top["degree"].iloc[26]]["region"] == "APAC").sum()))
R["max_core"] = int(cent["core"].max())

# ---------- 1h: degree distribution + power-law fit ----------
deg = np.array([d for _, d in H.degree()])
fit = powerlaw.Fit(deg, discrete=True, verbose=False)
Rl, pl = fit.distribution_compare("power_law", "lognormal", normalized_ratio=True)
Re, pe = fit.distribution_compare("power_law", "exponential", normalized_ratio=True)
R["powerlaw"] = dict(alpha=fit.power_law.alpha, xmin=int(fit.power_law.xmin),
                     tail_n=int((deg >= fit.power_law.xmin).sum()),
                     pl_vs_lognormal_R=Rl, pl_vs_lognormal_p=pl, pl_vs_exp_R=Re, pl_vs_exp_p=pe)

# ======================= FIGURES =======================
# F1 degree distribution: histogram (linear) + log-log CCDF by region
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
bins = np.arange(0, 61, 2)
ax[0].hist(deg, bins=bins, color="#2a78d6", edgecolor=SURF, linewidth=2)
ax[0].set_xlabel("Degree (number of co-editors)"); ax[0].set_ylabel("Number of people")
ax[0].set_title("Degree histogram (degree ≤ 60 shown, %d%% of nodes)" % round(100 * (deg <= 60).mean()),
                loc="left", fontsize=11, color=INK)
ax[0].grid(axis="y", color=GRID); ax[0].set_axisbelow(True)
for r in REG:
    d = np.sort(cent.loc[cent.region == r, "degree"].values)
    ccdf = 1 - np.arange(len(d)) / len(d)
    ax[1].loglog(d, ccdf, lw=2, color=COL[r], label=f"{r} (n={len(d)})")
x = np.logspace(np.log10(fit.power_law.xmin), np.log10(deg.max()), 50)
y = (x / fit.power_law.xmin) ** (1 - fit.power_law.alpha) * (deg >= fit.power_law.xmin).mean()
ax[1].loglog(x, y, "--", color=INK2, lw=1.5, label=f"power-law fit β={fit.power_law.alpha:.2f}")
ax[1].set_xlabel("Degree k (log)"); ax[1].set_ylabel("P(K ≥ k) (log)")
ax[1].set_title("Complementary CDF by region (log-log)", loc="left", fontsize=11, color=INK)
ax[1].legend(frameon=False, fontsize=9); ax[1].grid(color=GRID, which="major")
plt.tight_layout(); plt.savefig("fig/f1_degree_distribution.png"); plt.close()

# F2 small world comparison
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
labs = ["Real network", "Random ER\nG(n,m)", "Degree-preserving\nrandom"]
for a, vals, t in [(ax[0], [L, Ler, Lcf], "Avg. shortest path L"), (ax[1], [C, Cer, Ccf], "Avg. clustering C")]:
    b = a.bar(labs, vals, color=["#2a78d6", "#b8b7b0", "#8c8b85"], width=0.6, edgecolor=SURF, linewidth=2)
    a.bar_label(b, fmt="%.3f", padding=3, color=INK); a.set_title(t, loc="left", fontsize=11, color=INK)
    a.set_ylim(0, max(vals) * 1.2); a.grid(axis="y", color=GRID); a.set_axisbelow(True)
plt.tight_layout(); plt.savefig("fig/f2_small_world.png"); plt.close()

# F3 path length distribution
fig, ax = plt.subplots(figsize=(6, 3.6))
k_, v_ = zip(*R["path_length_hist"].items()); v_ = np.array(v_) / sum(v_)
b = ax.bar(k_, v_, color="#2a78d6", edgecolor=SURF, linewidth=2)
ax.bar_label(b, labels=[f"{x:.1%}" if x > 0.01 else "" for x in v_], padding=2, fontsize=9, color=INK)
ax.set_xlabel("Shortest-path length (hops)"); ax.set_ylabel("Share of pairs")
ax.set_title("Distance between all pairs", loc="left", fontsize=11, color=INK)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
plt.tight_layout(); plt.savefig("fig/f3_path_lengths.png"); plt.close()

# F4 full giant component (layout) & F5 k-core
def draw(g, fname, title, label_top=0, k_iter=60, seed=3):
    pos = nx.spring_layout(g, k=1.2 / np.sqrt(g.number_of_nodes()), iterations=k_iter, seed=seed, weight=None)
    fig, ax = plt.subplots(figsize=(10, 10))
    nx.draw_networkx_edges(g, pos, ax=ax, alpha=0.06 if g.number_of_edges() > 5000 else 0.15,
                           width=0.4, edge_color=INK2)
    dd = dict(g.degree())
    order = sorted(g, key=lambda v: dd[v])
    nx.draw_networkx_nodes(g, pos, nodelist=order, ax=ax, node_color=[COL[reg[v]] for v in order],
                           node_size=[6 + 0.35 * dd[v] for v in order], linewidths=0.4, edgecolors=SURF)
    if label_top:
        top = sorted(g, key=lambda v: -cent.at[v, "betweenness"])[:label_top]
        for v in top:
            ax.annotate(g.nodes[v]["label"], pos[v], fontsize=8, color=INK, xytext=(4, 4),
                        textcoords="offset points")
    for r in REG:
        ax.scatter([], [], s=60, color=COL[r], label=r)
    ax.legend(frameon=False, loc="upper left", fontsize=11); ax.set_title(title, loc="left", color=INK)
    ax.axis("off"); plt.tight_layout(); plt.savefig(fname); plt.close()
    return pos
pos_full = draw(H, "fig/f4_network_giant.png",
                f"Giant component: {n:,} people, {m:,} co-editing ties (size = degree)")
kc = 12
core = nx.k_core(H, kc)
R["k_core_used"] = dict(k=kc, n=core.number_of_nodes(), m=core.number_of_edges(),
                        regions=collections.Counter(reg[v] for v in core))
draw(core, "fig/f5_network_kcore.png", f"{kc}-core: {core.number_of_nodes()} most embedded people "
     "(labels = top-12 betweenness)", label_top=12, k_iter=120)

# F5b network coloured by repository (to show the 5 project communities)
REPO_COL = {"nuclei-templates": "#eb6834", "Azure-Sentinel": "#2a78d6", "sigma": "#1baf7a",
            "security_content": "#e87ba4", "detection-rules": "#6250d6"}
fig, ax = plt.subplots(figsize=(10, 10))
nx.draw_networkx_edges(H, pos_full, ax=ax, alpha=0.05, width=0.4, edge_color=INK2)
nx.draw_networkx_nodes(H, pos_full, ax=ax, node_color=[REPO_COL[H.nodes[v]["main_repo"]] for v in H],
                       node_size=[6 + 0.35 * H.degree(v) for v in H], linewidths=0.4, edgecolors=SURF)
for r_, c_ in REPO_COL.items():
    ax.scatter([], [], s=60, color=c_, label=r_)
ax.legend(frameon=False, loc="upper left"); ax.axis("off")
ax.set_title("Same layout, coloured by main repository", loc="left", color=INK)
plt.tight_layout(); plt.savefig("fig/f5b_network_by_repo.png"); plt.close()

# F6 centrality: top-15 betweenness, bars coloured by region + share of regions in top-100 vs population
top15 = cent.sort_values("betweenness", ascending=False).head(15)[::-1]
fig, ax = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1.4, 1]})
ax[0].barh(top15["label"], top15["betweenness"], color=[COL[r] for r in top15.region],
           edgecolor=SURF, linewidth=2, height=0.7)
ax[0].set_title("Top-15 betweenness centrality", loc="left", fontsize=11, color=INK)
ax[0].set_xlabel("Betweenness"); ax[0].grid(axis="x", color=GRID); ax[0].set_axisbelow(True)
from matplotlib.patches import Patch
ax[0].legend(handles=[Patch(color=COL[r], label=r) for r in REG], frameon=False, loc="lower right")
pop = cent.region.value_counts(normalize=True)
t100 = top100.region.value_counts(normalize=True)
xs = np.arange(2); left = np.zeros(2)
for r in REG:
    vals = np.array([pop.get(r, 0), t100.get(r, 0)])
    ax[1].barh(["All people", "Top-100\nbetweenness"], vals, left=left, color=COL[r], edgecolor=SURF,
               linewidth=2, label=r, height=0.55)
    for i, v in enumerate(vals):
        if v > 0.06:
            ax[1].text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", color="white", fontsize=10)
    left += vals
ax[1].set_xlim(0, 1); ax[1].set_title("Who are the brokers?", loc="left", fontsize=11, color=INK)
ax[1].legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.08))
plt.tight_layout(); plt.savefig("fig/f6_centrality.png"); plt.close()

# F7 region composition per repository (context for confounding)
ct = pd.crosstab(cent.repo, cent.region, normalize="index")[REG]
ctn = cent.repo.value_counts()
ct = ct.loc[ctn.index]
fig, ax = plt.subplots(figsize=(9, 3.8)); left = np.zeros(len(ct))
for r in REG:
    ax.barh([f"{i} (n={ctn[i]})" for i in ct.index], ct[r], left=left, color=COL[r], edgecolor=SURF,
            linewidth=2, label=r, height=0.65)
    for i, v in enumerate(ct[r]):
        if v > 0.07: ax.text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", color="white", fontsize=9)
    left += ct[r].values
ax.invert_yaxis(); ax.set_xlim(0, 1)
ax.set_title("Region mix inside each project", loc="left", fontsize=11, color=INK)
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.08))
plt.tight_layout(); plt.savefig("fig/f7_region_by_repo.png"); plt.close()

json.dump(R, open("data/part1.json", "w"), indent=1, default=float)
print(json.dumps({k: R[k] for k in ["nodes_full", "nodes_giant", "edges_giant", "basic", "small_world",
                                    "powerlaw", "top100_betweenness_region", "k_core_used",
                                    "centrality_by_region_median_degree"]}, indent=1, default=float))
