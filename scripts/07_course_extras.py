"""Step 7 - course-aligned extras: Freeman centralization, G(n,p) predictions, neighborhood overlap, Onnela edge removal.
Output: data/course_extra.json, data/edge_overlap.csv, fig/g8_strong_weak_ties.png
Code written with the help of an AI assistant (Claude) - declared per course integrity rules.
"""
import json, numpy as np, networkx as nx, pandas as pd, math, random
from scipy.stats import poisson, spearmanr
G=nx.read_graphml("data/graph.graphml")
H=G.subgraph(max(nx.connected_components(G),key=len)).copy()
n,m=H.number_of_nodes(),H.number_of_edges()
c=pd.read_csv("data/centrality.csv",index_col=0)
R={}
# Freeman centralization
k=c.degree.values; R["deg_centralization"]=float((k.max()-k).sum()/((n-1)*(n-2)))
b=c.betweenness.values; R["btw_centralization"]=float((b.max()-b).sum()/(n-1))
cl=c.closeness.values; R["clo_centralization"]=float((cl.max()-cl).sum()*(2*n-3)/((n-1)*(n-2)))
R["closeness_min_max"]=[float(cl.min()),float(cl.max())]
# ER predictions
z=2*m/n; p=2*m/(n*(n-1)); R["z"]=z; R["p"]=p
R["er_P_k_le_5"]=float(poisson.cdf(5,z)); R["er_expected_le5"]=float(n*poisson.cdf(5,z))
R["obs_le5"]=int((k<=5).sum()); R["er_P_k1"]=float(poisson.pmf(1,z))
R["er_expected_ge100"]=float(n*poisson.sf(99,z)); R["obs_ge100"]=int((k>=100).sum())
R["er_sd"]=math.sqrt(z); R["obs_sd"]=float(k.std())
# neighborhood overlap
w=nx.get_edge_attributes(H,"weight")
rows=[]
for u,v in H.edges():
    Nu,Nv=set(H[u]),set(H[v]); inter=len(Nu&Nv); uni=len(Nu|Nv)-2
    o=inter/uni if uni>0 else 0.0
    rows.append((u,v,float(w[(u,v)]),o,inter))
E=pd.DataFrame(rows,columns=["u","v","w","O","common"])
R["local_bridges"]=int((E.common==0).sum()); R["local_bridges_share"]=float((E.common==0).mean())
R["O_mean"]=float(E.O.mean()); R["O_median"]=float(E.O.median())
rho,pv=spearmanr(E.w,E.O); R["spearman_w_O"]=[float(rho),float(pv)]
E["pct"]=E.w.rank(pct=True,method="average")
bins=np.linspace(0,1,11); E["bin"]=pd.cut(E.pct,bins,include_lowest=True)
g=E.groupby("bin",observed=True).agg(O=("O","mean"),w=("w","mean"),n=("O","size"))
R["O_by_decile"]=[[round(float(r.w),2),round(float(r.O),3),int(r.n)] for r in g.itertuples()]
R["w_dist"]={"w1_share":float((E.w==1).mean()),"median":float(E.w.median()),"max":float(E.w.max())}
# weight ties: unique values
R["n_unique_w"]=int(E.w.nunique())
# local bridges by weight
R["lb_w_median"]=float(E[E.common==0].w.median()) if (E.common==0).any() else None
# cross-region overlap
reg=nx.get_node_attributes(H,"region"); E["cross"]=[reg[a]!=reg[b] for a,b in zip(E.u,E.v)]
R["O_cross_vs_within"]=[float(E[E.cross].O.mean()),float(E[~E.cross].O.mean())]
R["w_cross_vs_within"]=[float(E[E.cross].w.mean()),float(E[~E.cross].w.mean())]
# Onnela removal: strong-first vs weak-first (ties broken randomly)
rng=np.random.default_rng(7)
E["tb"]=rng.random(len(E))
def curve(order):
    g2=H.copy(); out=[(0,1.0)]; step=len(order)//20
    for i,(a,bb) in enumerate(order,1):
        g2.remove_edge(a,bb)
        if i%step==0: out.append((i/len(order),len(max(nx.connected_components(g2),key=len))/n))
    return out
strong=E.sort_values(["w","tb"],ascending=[False,True])[["u","v"]].values.tolist()
weak=E.sort_values(["w","tb"],ascending=[True,True])[["u","v"]].values.tolist()
R["remove_strong_first"]=curve(strong); R["remove_weak_first"]=curve(weak)
json.dump(R,open("data/course_extra.json","w"),indent=1)
E.to_csv("data/edge_overlap.csv",index=False)
for kk,vv in R.items():
    if not kk.startswith("remove"): print(kk,vv)
print("strong",[ (round(a,2),round(b,3)) for a,b in R["remove_strong_first"]])
print("weak",[ (round(a,2),round(b,3)) for a,b in R["remove_weak_first"]])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
INK,INK2,GRID,SURF="#0b0b0b","#52514e","#e4e3df","#fcfcfb"
E=pd.read_csv("data/edge_overlap.csv"); R=json.load(open("data/course_extra.json"))
bins=[0,1,2,5,20,1e9]; lab=["1","2","3–5","6–20",">20"]
E["g"]=pd.cut(E.w,bins,labels=lab)
G=E.groupby("g",observed=True).agg(O=("O","mean"),n=("O","size"),lb=("common",lambda s:(s==0).mean()))
print(G); R["O_by_wgroup"]={k:{"O":round(float(r.O),3),"n":int(r.n),"lb_share":round(float(r.lb),4)} for k,r in G.iterrows()}
json.dump(R,open("data/course_extra.json","w"),indent=1)
fig,ax=plt.subplots(1,2,figsize=(12,4.4),gridspec_kw={"width_ratios":[1,1.25]})
b=ax[0].bar(lab,G.O,color="#2a78d6",edgecolor=SURF,lw=2)
for rect,(o,nn) in zip(b,zip(G.O,G.n)): ax[0].text(rect.get_x()+rect.get_width()/2,o+0.01,f"{o:.2f}\n(n={nn:,})",ha="center",va="bottom",fontsize=9,color=INK)
ax[0].set_ylim(0,0.7); ax[0].set_xlabel("Tie strength w (shared files)"); ax[0].set_ylabel("Mean neighborhood overlap O")
ax[0].set_title("Overlap by tie strength",loc="left",fontsize=11,color=INK); ax[0].grid(axis="y",color=GRID); ax[0].set_axisbelow(True)
s=np.array(R["remove_strong_first"]); w=np.array(R["remove_weak_first"])
ax[1].plot(s[:,0],s[:,1],color="#eb6834",lw=2.2,label="Strongest ties removed first")
ax[1].plot(w[:,0],w[:,1],color="#2a78d6",lw=2.2,label="Weakest ties removed first")
ax[1].set_xlabel("Fraction of ties removed"); ax[1].set_ylabel("Share of people in giant component")
ax[1].set_ylim(0,1.03); ax[1].grid(color=GRID); ax[1].legend(frameon=False,loc="lower left")
ax[1].set_title("Edge removal by strength (Onnela et al. test)",loc="left",fontsize=11,color=INK)
plt.tight_layout(); plt.savefig("fig/g8_strong_weak_ties.png"); plt.close()
