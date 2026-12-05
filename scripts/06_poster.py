"""Step 6 – additions for the printed poster deck (lecturer's structure guidelines):
 power-law exponent per colour + whole graph, and a readable aggregated network figure.
Output: fig/p1_powerlaw_by_colour.png, fig/p2_group_network.png, data/poster.json
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, itertools, collections
import numpy as np, networkx as nx, powerlaw
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

REG = ["Americas", "EMEA", "APAC"]
COL = {"Americas": "#2a78d6", "APAC": "#eb6834", "EMEA": "#1baf7a", "All": "#3b3b3b"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white", "axes.facecolor": "white", "savefig.dpi": 170})
G = nx.read_graphml("data/graph.graphml")
H = G.subgraph(max(nx.connected_components(G), key=len)).copy()
reg = nx.get_node_attributes(H, "region"); repo = nx.get_node_attributes(H, "main_repo")
R = {}

# ---------- power law per colour ----------
fits = {}
fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), sharex=True, sharey=True)
for ax, r in zip(axes.flat, ["All"] + REG):
    d = np.array([k for n, k in H.degree() if r == "All" or reg[n] == r])
    f = powerlaw.Fit(d, discrete=True, verbose=False)
    Rl, pl = f.distribution_compare("power_law", "lognormal", normalized_ratio=True)
    Re, pe = f.distribution_compare("power_law", "exponential", normalized_ratio=True)
    fits[r] = dict(n=int(len(d)), alpha=round(float(f.power_law.alpha), 2), sigma=round(float(f.power_law.sigma), 3),
                   xmin=int(f.power_law.xmin), tail=int((d >= f.power_law.xmin).sum()),
                   R_lognormal=round(float(Rl), 2), p_lognormal=float(pl), R_exp=round(float(Re), 2), p_exp=float(pe))
    s = np.sort(d); cc = 1 - np.arange(len(s)) / len(s)
    ax.loglog(s, cc, "o", ms=3.5, color=COL[r], alpha=.55, mec="none", label="data (every developer)")
    xm = f.power_law.xmin; x = np.logspace(np.log10(xm), np.log10(d.max()), 50)
    ax.loglog(x, (x / xm) ** (1 - f.power_law.alpha) * (d >= xm).mean(), "--", color=INK, lw=2,
              label=f"power-law fit: α = {f.power_law.alpha:.2f} (k ≥ {int(xm)})")
    ax.set_title(f"{'All developers' if r == 'All' else r}  (n = {len(d):,})", loc="left", fontsize=14, color=INK, weight="bold")
    ax.legend(frameon=False, fontsize=11, loc="lower left"); ax.grid(color=GRID, which="major")
for ax in axes[1]: ax.set_xlabel("Degree k = number of co-editors (log scale)")
for ax in axes[:, 0]: ax.set_ylabel("Share of developers with degree ≥ k\nP(K ≥ k), log scale")
plt.tight_layout(); plt.savefig("fig/p1_powerlaw_by_colour.png"); plt.close()
R["powerlaw"] = fits

# ---------- aggregated network: 5 projects x 3 colours = 15 group-nodes ----------
REPOS = ["Azure-Sentinel", "nuclei-templates", "sigma", "security_content", "detection-rules"]
SHORT = {"Azure-Sentinel": "Azure Sentinel", "nuclei-templates": "nuclei-templates", "sigma": "Sigma",
         "security_content": "Splunk", "detection-rules": "Elastic"}
size = collections.Counter((repo[n], reg[n]) for n in H)
w = collections.Counter()
for u, v in H.edges():
    a, b = (repo[u], reg[u]), (repo[v], reg[v])
    if a != b: w[tuple(sorted([a, b]))] += 1
self_w = collections.Counter((repo[u], reg[u]) for u, v in H.edges() if (repo[u], reg[u]) == (repo[v], reg[v]))
cross_repo = sum(c for (a, b), c in w.items() if a[0] != b[0])
R["group_network"] = dict(sizes={f"{a}|{b}": c for (a, b), c in size.items()},
                          cross_project_edges=int(cross_repo), total_edges=H.number_of_edges(),
                          within_project_share=round(1 - cross_repo / H.number_of_edges(), 4))
pos = {}
for i, rp in enumerate(REPOS):
    ang = np.pi / 2 + 2 * np.pi * i / len(REPOS); cx, cy = 3.0 * np.cos(ang), 3.0 * np.sin(ang)
    for j, r in enumerate(REG):
        a2 = ang + np.pi + (j - 1) * 0.9
        pos[(rp, r)] = (cx + 0.95 * np.cos(a2), cy + 0.95 * np.sin(a2))
fig, ax = plt.subplots(figsize=(12, 10))
maxw = max(w.values())
for (a, b), c in sorted(w.items(), key=lambda x: x[1]):
    if c < 25: continue
    same = a[0] == b[0]
    ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color=INK2 if same else "#9b2c2c",
            lw=0.4 + 9 * c / maxw, alpha=.35 if same else .55, zorder=1, solid_capstyle="round")
for (rp, r), (x, y) in pos.items():
    n = size[(rp, r)]
    if n == 0: continue
    ax.scatter(x, y, s=220 + n * 4.2, color=COL[r], edgecolor="white", lw=2, zorder=3)
    if n >= 100: ax.text(x, y, str(n), ha="center", va="center", fontsize=12, color="white", weight="bold", zorder=4)
    else: ax.text(x + .32, y + .1, str(n), ha="left", va="center", fontsize=12, color=INK, weight="bold", zorder=4)
for i, rp in enumerate(REPOS):
    ang = np.pi / 2 + 2 * np.pi * i / len(REPOS)
    ax.text(4.55 * np.cos(ang), 4.55 * np.sin(ang), SHORT[rp], ha="center", va="center", fontsize=16, weight="bold", color=INK)
for j, r in enumerate(REG):
    ax.scatter([], [], s=160, color=COL[r], label=r)
ax.plot([], [], color=INK2, lw=4, alpha=.5, label="ties inside the same project")
ax.plot([], [], color="#9b2c2c", lw=4, alpha=.7, label="ties between different projects")
ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(.5, -.06), ncol=3, fontsize=12)
ax.set_title(f"The network summarised: circle = developers of one colour in one project (number = people)\n"
             f"line width = number of co-editing ties · only {cross_repo:,} of {H.number_of_edges():,} ties "
             f"({cross_repo / H.number_of_edges():.1%}) cross between projects", fontsize=13, color=INK, loc="left")
ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-5.7, 5.7); ax.set_ylim(-4.6, 4.9)
plt.tight_layout(); plt.savefig("fig/p2_group_network.png", bbox_inches="tight"); plt.close()

json.dump(R, open("data/poster.json", "w"), indent=1, default=float)
print(json.dumps(R["powerlaw"], indent=1)); print(R["group_network"]["cross_project_edges"], R["group_network"]["within_project_share"])
print(sorted(size.items(), key=lambda x: -x[1]))
