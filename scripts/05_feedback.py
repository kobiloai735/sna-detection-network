"""Step 5 – additions after the lecturer's feedback:
 (1)(3) full-range degree distribution, per colour   (2) one sub-network per time-zone region
 (4) who holds the maximum of every centrality measure   (5) deep profile of the degree-640 node
 (6) descriptive facts about the data   (7) every chart prints its numbers
Output: fig/g*.png, data/feedback.json
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, runpy, collections, datetime
import numpy as np, pandas as pd, networkx as nx
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

REG = ["Americas", "EMEA", "APAC"]
COL = {"Americas": "#2a78d6", "APAC": "#eb6834", "EMEA": "#1baf7a"}
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "savefig.dpi": 160})
R = {}

# ---------- re-use step 2 (identity resolution) to tie every commit to its node ----------
g2 = runpy.run_path(__import__("os").path.join(__import__("os").path.dirname(__file__), "02_build_graph.py"))
commits, pid, MAP = g2["commits"], g2["pid"], g2["MAP"]
G = nx.read_graphml("data/graph.graphml")
H = G.subgraph(max(nx.connected_components(G), key=len)).copy()
reg = nx.get_node_attributes(G, "region"); lab = nx.get_node_attributes(G, "label")
cent = pd.read_csv("data/centrality.csv", index_col=0)

rows = []
for c in commits:
    u = MAP.get(pid(c))
    if u is None or u not in G:            # unknown-region identities were dropped
        continue
    d = c["date"]
    rows.append(dict(u=u, repo=c["repo"], year=int(d[:4]), hour=int(d[11:13]),
                     wday=datetime.date.fromisoformat(d[:10]).weekday(), nfiles=len(c["files"]),
                     region=reg[u], local=c["ce"] != "noreply@github.com", files=c["files"], date=d[:10]))
C = pd.DataFrame(rows)

# ============ (6) FACTS ABOUT THE DATA ============
per_person = C.groupby("u").size()
F = dict(
    commits_colored=len(C), people=G.number_of_nodes(),
    commits_by_region=C.region.value_counts().reindex(REG).to_dict(),
    people_by_region={r: int(sum(1 for n in G if reg[n] == r)) for r in REG},
    commits_per_person_median=float(per_person.median()), commits_per_person_mean=float(per_person.mean()),
    one_commit_people=int((per_person == 1).sum()), one_commit_share=float((per_person == 1).mean()),
    top1pct_commit_share=float(per_person.sort_values(ascending=False).head(len(per_person) // 100).sum() / len(C)),
    files_per_commit_median=float(C.nfiles.median()),
    unique_files=int(len({(r, f) for r, fs in zip(C.repo, C.files) for f in fs})),
    weekend_share_by_region={r: float(C[C.region == r].wday.isin([5, 6]).mean()) for r in REG},
    by_year=C.groupby(["year", "region"]).size().unstack().reindex(columns=REG).fillna(0).astype(int).to_dict("index"),
    by_repo=C.groupby("repo").agg(commits=("u", "size"), people=("u", "nunique")).sort_values("commits", ascending=False).to_dict("index"),
    top_committers=[dict(name=lab[u], region=reg[u], commits=int(n)) for u, n in per_person.sort_values(ascending=False).head(10).items()],
)
# peak local hour per region (commits made from the developer's own machine)
loc = C[C.local]
F["hour_share"] = {r: (loc[loc.region == r].hour.value_counts(normalize=True).sort_index().reindex(range(24), fill_value=0)).round(4).tolist() for r in REG}
F["peak_hour"] = {r: int(np.argmax(F["hour_share"][r])) for r in REG}
R["facts"] = F

# ============ (1)(3) DEGREE DISTRIBUTION – FULL RANGE, PER COLOUR ============
deg = pd.Series(dict(H.degree()))
dstat = {}
for r in REG + ["All"]:
    d = deg if r == "All" else deg[[n for n in H if reg[n] == r]]
    top = d.idxmax()
    dstat[r] = dict(n=int(len(d)), mean=round(float(d.mean()), 1), median=float(d.median()),
                    p75=float(d.quantile(.75)), p90=float(d.quantile(.90)), p99=float(d.quantile(.99)),
                    max=int(d.max()), max_name=lab[top], max_repo=H.nodes[top]["main_repo"],
                    deg1_share=round(float((d == 1).mean()), 3), le60_share=round(float((d <= 60).mean()), 3),
                    over100=int((d > 100).sum()))
R["degree_by_region"] = dstat
R["top10_degree"] = [dict(name=lab[n], region=reg[n], repo=H.nodes[n]["main_repo"], degree=int(k))
                     for n, k in deg.sort_values(ascending=False).head(10).items()]
BINS = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 200), (201, 400), (401, 700)]
BLAB = ["1", "2", "3", "4–5", "6–10", "11–20", "21–50", "51–100", "101–200", "201–400", "401–640"]
binned = {r: [int(((deg[[n for n in H if reg[n] == r]] >= a) & (deg[[n for n in H if reg[n] == r]] <= b)).sum()) for a, b in BINS] for r in REG}
R["degree_bins"] = dict(labels=BLAB, counts=binned)

fig, axes = plt.subplots(3, 1, figsize=(12, 9.6), sharex=True)
for ax, r in zip(axes, REG):
    v = binned[r]; b = ax.bar(range(len(v)), v, color=COL[r], edgecolor=SURF, linewidth=2, width=0.78)
    ax.bar_label(b, labels=[str(x) if x else "" for x in v], padding=2, fontsize=10, color=INK)
    s = dstat[r]
    ax.set_title(f"{r}: n={s['n']}, median={s['median']:.0f}, mean={s['mean']}, max={s['max']} ({s['max_name']})",
                 loc="left", fontsize=11.5, color=INK)
    ax.set_ylim(0, max(v) * 1.22); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); ax.set_ylabel("People")
axes[-1].set_xticks(range(len(BLAB)), BLAB); axes[-1].set_xlabel("Degree (number of co-editors) – full range 1 to 640, wider bins at the top")
plt.tight_layout(); plt.savefig("fig/g3_degree_by_region_full.png"); plt.close()

# box/strip on log scale with maxima named
fig, ax = plt.subplots(figsize=(11, 4.4))
rng = np.random.default_rng(3)
for i, r in enumerate(REG):
    d = deg[[n for n in H if reg[n] == r]].values
    ax.scatter(d, i + rng.uniform(-.28, .28, len(d)), s=7, color=COL[r], alpha=.35, linewidths=0)
    q1, q2, q3 = np.percentile(d, [25, 50, 75])
    ax.plot([q1, q3], [i, i], color=INK, lw=6, alpha=.7, solid_capstyle="butt"); ax.plot([q2], [i], "o", color="white", ms=6, mec=INK)
    top = deg[[n for n in H if reg[n] == r]].idxmax()
    ax.annotate(f"max {int(deg[top])}: {lab[top]}", (deg[top], i), xytext=(-10, 26), textcoords="offset points",
                ha="right", bbox=dict(boxstyle="round,pad=0.2", fc=SURF, ec="none"), fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=.8))
ax.set_xscale("log"); ax.set_yticks(range(3), REG); ax.set_xlabel("Degree (log scale) – every dot is one developer; bar = middle 50%, white dot = median")
ax.set_xticks([1, 2, 5, 10, 20, 50, 100, 200, 640], ["1", "2", "5", "10", "20", "50", "100", "200", "640"])
ax.grid(axis="x", color=GRID); ax.set_axisbelow(True); ax.set_ylim(-.6, 2.7)
plt.tight_layout(); plt.savefig("fig/g3b_degree_strip.png"); plt.close()

# ============ (2) ONE NETWORK PER TIME-ZONE REGION ============
sub = {}
fig, axes = plt.subplots(1, 3, figsize=(16, 6))
for ax, r in zip(axes, REG):
    S = H.subgraph([n for n in H if reg[n] == r]).copy()
    comps = sorted(nx.connected_components(S), key=len, reverse=True)
    Sg = S.subgraph(comps[0]).copy()
    sd = dict(S.degree()); top = max(sd, key=sd.get)
    sub[r] = dict(nodes=S.number_of_nodes(), edges=S.number_of_edges(), density=round(nx.density(S), 4),
                  components=len(comps), isolated=sum(len(c) == 1 for c in comps), giant=len(comps[0]),
                  giant_share=round(len(comps[0]) / S.number_of_nodes(), 3), avg_degree=round(2 * S.number_of_edges() / S.number_of_nodes(), 1),
                  clustering=round(nx.average_clustering(S), 3), diameter_giant=nx.diameter(Sg),
                  avg_path_giant=round(nx.average_shortest_path_length(Sg), 2), max_name=lab[top], max_deg=int(sd[top]),
                  cross_edges=int(sum(1 for n in S for m in H[n] if reg[m] != r)))
    pos = nx.spring_layout(Sg, k=1.4 / np.sqrt(len(Sg)), iterations=70, seed=5)
    nx.draw_networkx_edges(Sg, pos, ax=ax, alpha=.07, width=.4, edge_color=INK2)
    dd = dict(Sg.degree()); order = sorted(Sg, key=dd.get)
    nx.draw_networkx_nodes(Sg, pos, nodelist=order, ax=ax, node_color=COL[r], node_size=[5 + .5 * dd[n] for n in order],
                           linewidths=.3, edgecolors=SURF)
    ax.annotate(lab[top], pos[top], fontsize=9, color=INK, xytext=(5, 5), textcoords="offset points") if top in pos else None
    s = sub[r]
    ax.set_title(f"{r}\n{s['nodes']} people · {s['edges']:,} internal ties · {s['components']} components\n"
                 f"largest piece {s['giant']} ({s['giant_share']:.0%}) · density {s['density']}", fontsize=11, color=INK)
    ax.axis("off")
plt.tight_layout(); plt.savefig("fig/g4_region_subnetworks.png"); plt.close()
R["region_subnetworks"] = sub

# mixing matrix with counts AND obs/expected printed in every cell
m = np.zeros((3, 3))
for u, v in H.edges():
    i, j = REG.index(reg[u]), REG.index(reg[v]); m[i, j] += 1
    if i != j: m[j, i] += 1
fig, ax = plt.subplots(figsize=(6.4, 5))
im = ax.imshow(m, cmap="Blues")
for i in range(3):
    for j in range(3):
        ax.text(j, i, f"{int(m[i, j]):,}", ha="center", va="center", fontsize=14,
                color="white" if m[i, j] > m.max() * .6 else INK)
ax.set_xticks(range(3), REG); ax.set_yticks(range(3), REG)
ax.set_title("Number of ties between every pair of regions", loc="left", fontsize=11, color=INK)
for s in ax.spines.values(): s.set_visible(False)
plt.tight_layout(); plt.savefig("fig/g7_mixing_counts.png"); plt.close()

# ============ (4) WHO HOLDS THE MAXIMUM OF EACH CENTRALITY MEASURE ============
M = {"degree": "Degree", "betweenness": "Betweenness", "closeness": "Closeness", "eigenvector": "Eigenvector", "pagerank": "PageRank"}
cmax = {}
for k, name in M.items():
    row = {"overall": None}
    top = cent[k].idxmax(); row["overall"] = dict(name=cent.at[top, "label"], region=cent.at[top, "region"],
                                                   repo=cent.at[top, "repo"], value=float(cent.at[top, k]))
    for r in REG:
        cr = cent[cent.region == r]; t = cr[k].idxmax()
        row[r] = dict(name=cr.at[t, "label"], repo=cr.at[t, "repo"], value=float(cr.at[t, k]))
    cmax[name] = row
R["centrality_max"] = cmax

fig, ax = plt.subplots(figsize=(11, 6))
for r in REG:
    cr = cent[cent.region == r]
    ax.scatter(cr.degree, cr.betweenness + 1e-6, s=10, color=COL[r], alpha=.45, label=r, linewidths=0)
lab_nodes = {cent.degree.idxmax(), cent.betweenness.idxmax(), cent.closeness.idxmax(), cent.eigenvector.idxmax(), cent.pagerank.idxmax()}
for r in REG:
    cr = cent[cent.region == r]; lab_nodes |= {cr.degree.idxmax(), cr.betweenness.idxmax()}
MAN = {"Dhiyaneshwaran": (-70, -6), "Prince Chaddha": (-70, 22), "v-sabiraj": (-40, -40), "Niels Hofmans": (16, 10),
       "Aaron Hoffman": (-24, 26), "Shain": (-60, -70), "Ofer Shezaf": (-120, -30)}
for n in lab_nodes:
    tags = [M[k] for k in M if cent[k].idxmax() == n]
    nm = cent.at[n, "label"]
    t = f"{nm} (deg {int(cent.at[n, 'degree'])})" + (f"\nmax: {', '.join(tags)}" if tags else "")
    dx, dy = MAN.get(nm, (12, 12))
    ax.annotate(t, (cent.at[n, "degree"], cent.at[n, "betweenness"] + 1e-6), xytext=(dx, dy), textcoords="offset points",
                ha="left" if dx > 0 else "right", fontsize=9.5, color=INK,
                bbox=dict(boxstyle="round,pad=0.2", fc=SURF, ec="none", alpha=.85),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=.7))
    ax.scatter([cent.at[n, "degree"]], [cent.at[n, "betweenness"] + 1e-6], s=46, facecolor="none", edgecolor=INK, lw=1.2)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_ylim(1e-6, 2.5)
ax.set_xlabel("Degree (log)"); ax.set_ylabel("Betweenness (log; 0 shown at bottom)")
ax.set_title("Popular is not the same as bridging: maxima of each measure circled", loc="left", fontsize=11, color=INK)
ax.legend(frameon=False, loc="lower right"); ax.grid(color=GRID); ax.set_axisbelow(True)
plt.tight_layout(); plt.savefig("fig/g5_centrality_max.png"); plt.close()

# ============ (5) WHO IS THE DEGREE-640 DEVELOPER ============
star = cent.degree.idxmax(); second = cent.degree.drop(star).idxmax()
Cs = C[C.u == star]
nb = list(H[star]); nbr = collections.Counter(reg[n] for n in nb)
nuc = [n for n in H if H.nodes[n]["main_repo"] == H.nodes[star]["main_repo"]]
nuc_reg = collections.Counter(reg[n] for n in nuc)
w = sorted(((H[star][n]["weight"], n) for n in nb), reverse=True)
leaves = [n for n in nb if H.degree(n) == 1]
star_files = {f for fs in Cs.files for f in fs}
repo_files = {f for fs in C[C.repo == H.nodes[star]["main_repo"]].files for f in fs}
H2 = H.copy(); H2.remove_node(star)
P = dict(
    name=lab[star], region=reg[star], repo=H.nodes[star]["main_repo"], tz_median=float(H.nodes[star]["tz_median"]),
    degree=int(H.degree(star)), degree_normalized=round(H.degree(star) / (H.number_of_nodes() - 1), 3),
    strength=int(H.degree(star, weight="weight")), commits=int(len(Cs)), first=Cs.date.min(), last=Cs.date.max(),
    commits_by_year=Cs.year.value_counts().sort_index().to_dict(), files_touched=len(star_files),
    share_of_repo_files=round(len(star_files) / len(repo_files), 3),
    share_of_repo_people=round(len(nb) / (len(nuc) - 1), 3),
    neighbours_by_region=dict(nbr), repo_population_by_region=dict(nuc_reg),
    neighbours_only_him=len(leaves), neighbours_only_him_share=round(len(leaves) / len(nb), 3),
    neighbour_median_degree=float(np.median([H.degree(n) for n in nb])),
    top_coeditors=[dict(name=lab[n], region=reg[n], shared_files=int(k)) for k, n in w[:8]],
    ranks={k: int(cent[k].rank(ascending=False)[star]) for k in M},
    second=dict(name=lab[second], degree=int(H.degree(second)), region=reg[second]),
    jaccard_with_second=round(len(set(nb) & set(H[second])) / len(set(nb) | set(H[second])), 3),
    shared_neighbours_with_second=len(set(nb) & set(H[second])),
    after_removal_giant=round(len(max(nx.connected_components(H2), key=len)) / (H.number_of_nodes() - 1), 4),
    after_removal_isolated=sum(1 for n in nb if H2.degree(n) == 0),
    hour_share=Cs[Cs.local].hour.value_counts(normalize=True).sort_index().reindex(range(24), fill_value=0).round(3).tolist(),
    weekend_share=round(float(Cs.wday.isin([5, 6]).mean()), 3),
)
R["star"] = P

fig = plt.figure(figsize=(15, 6.2))
gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1], hspace=.55, wspace=.18)
ax = fig.add_subplot(gs[:, 0])
# ego network: neighbours on rings by region sector, distance = 1/shared files
ang0 = {"Americas": 0, "EMEA": 2 * np.pi / 3, "APAC": 4 * np.pi / 3}
by_r = {r: sorted([n for n in nb if reg[n] == r], key=lambda n: -H[star][n]["weight"]) for r in REG}
pos = {star: (0, 0)}
for r in REG:
    k = len(by_r[r])
    for i, n in enumerate(by_r[r]):
        a = ang0[r] + (i + .5) / max(k, 1) * (2 * np.pi / 3) * .92
        rad = 1.0 + .9 * (1 - min(H[star][n]["weight"], 40) / 40)
        pos[n] = (rad * np.cos(a), rad * np.sin(a))
for n in nb:
    ax.plot([0, pos[n][0]], [0, pos[n][1]], color=COL[reg[n]], alpha=.12, lw=.5)
ax.scatter([pos[n][0] for n in nb], [pos[n][1] for n in nb], s=[6 + 1.2 * min(H[star][n]["weight"], 60) for n in nb],
           c=[COL[reg[n]] for n in nb], alpha=.8, linewidths=0)
ax.scatter([0], [0], s=420, color=COL[reg[star]], edgecolor=INK, lw=1.5, zorder=5)
ax.text(0, -.28, f"{lab[star]}\n640 co-editors", ha="center", va="top", fontsize=10, color=INK, zorder=6)
for r in REG:
    a = ang0[r] + np.pi / 3
    ax.text(2.42 * np.cos(a), 2.42 * np.sin(a), f"{r}\n{nbr[r]} people", ha="center", va="center", fontsize=11, color=COL[r], weight="bold")
ax.set_xlim(-2.9, 2.9); ax.set_ylim(-2.9, 2.9); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Ego network: closer & bigger = more shared files", loc="left", fontsize=11, color=INK)
ax2 = fig.add_subplot(gs[0, 1])
x = np.arange(3); wbar = .38
v1 = [nbr[r] / len(nb) for r in REG]; v2 = [nuc_reg[r] / len(nuc) for r in REG]
b1 = ax2.bar(x - wbar / 2, v1, wbar, color=[COL[r] for r in REG], edgecolor=SURF, lw=2)
b2 = ax2.bar(x + wbar / 2, v2, wbar, color=[COL[r] for r in REG], alpha=.35, edgecolor=SURF, lw=2)
ax2.bar_label(b1, labels=[f"{v:.0%}" for v in v1], fontsize=9.5); ax2.bar_label(b2, labels=[f"{v:.0%}" for v in v2], fontsize=9.5)
ax2.set_xticks(x, REG); ax2.set_ylim(0, .62); ax2.set_yticks([])
ax2.set_title("His co-editors (solid) vs all nuclei-templates people (faded)", loc="left", fontsize=10.5, color=INK)
ax3 = fig.add_subplot(gs[1, 1])
yrs = sorted(P["commits_by_year"]); vals = [P["commits_by_year"][y] for y in yrs]
b3 = ax3.bar([str(y) for y in yrs], vals, color=COL[reg[star]], edgecolor=SURF, lw=2)
ax3.bar_label(b3, labels=[f"{v:,}" for v in vals], fontsize=9.5); ax3.set_yticks([]); ax3.set_ylim(0, max(vals) * 1.25)
ax3.set_title(f"His commits per year ({len(Cs):,} in total)", loc="left", fontsize=10.5, color=INK)
plt.savefig("fig/g6_star_profile.png", bbox_inches="tight"); plt.close()

# ============ (6) FACT FIGURES ============
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
yrs = sorted(F["by_year"]); bottom = np.zeros(len(yrs))
for r in REG:
    v = np.array([F["by_year"][y][r] for y in yrs])
    ax[0].bar([str(y) for y in yrs], v, bottom=bottom, color=COL[r], edgecolor=SURF, lw=2, label=r)
    for i, (b, vv) in enumerate(zip(bottom, v)):
        if vv > 1200: ax[0].text(i, b + vv / 2, f"{vv:,}", ha="center", va="center", color="white", fontsize=9)
    bottom += v
for i, t in enumerate(bottom): ax[0].text(i, t + 300, f"{int(t):,}", ha="center", fontsize=10, color=INK)
ax[0].set_title("Commits per year by region (2026 = Jan–9 Nov)", loc="left", fontsize=11, color=INK)
ax[0].legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, -.08)); ax[0].set_yticks([]); ax[0].set_ylim(0, bottom.max() * 1.12)
for r in REG:
    ax[1].plot(range(24), np.array(F["hour_share"][r]) * 100, color=COL[r], lw=2.2, label=f"{r} (peak {F['peak_hour'][r]}:00)")
ax[1].set_xticks(range(0, 24, 3), [f"{h}:00" for h in range(0, 24, 3)]); ax[1].set_ylabel("% of the region's commits")
ax[1].set_title("Local hour of each commit: everyone works office hours", loc="left", fontsize=11, color=INK)
ax[1].legend(frameon=False, fontsize=9); ax[1].grid(color=GRID); ax[1].set_axisbelow(True)
plt.tight_layout(); plt.savefig("fig/g1_facts.png"); plt.close()

json.dump(R, open("data/feedback.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o), ensure_ascii=False)
print(json.dumps({k: R[k] for k in ["degree_by_region", "region_subnetworks", "centrality_max", "star"]}, indent=1,
                 default=lambda o: o.item() if hasattr(o, "item") else str(o), ensure_ascii=False))
print(json.dumps({k: v for k, v in F.items() if k not in ("hour_share",)}, indent=1, default=str, ensure_ascii=False))
