"""Step 2 – identities, node colour (region from commit time-zone), co-editing edges.
Output: data/graph.graphml, data/nodes.csv, data/edges.csv, data/build_stats.json
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, re, collections, itertools, statistics
import networkx as nx, pandas as pd

MAX_FILES_PER_COMMIT = 50          # bulk refactors / mass renames are not "collaboration"
BOT_NAME = re.compile(r"\[bot\]|^github action|^github bot|pdbot|mostinterestingbot|research[- ]bot|"
                      r"autodeploy|templates bot|trade bot|^copilot", re.I)
BOT_MAIL = {"action@github.com", "ghost@users.noreply.github.com", "noreply@github.com",
            "bot@projectdiscovery.io", "ghbot@projectdiscovery.io", "bot@nuclei-templates.com",
            "autodeploy@actions", "", "you@example.com", "fix@example.com", "someone@example.com",
            "no@example.com"}   # placeholder e-mails shared by different people
GENERIC = {"root", "ubuntu", "admin", "user", "unknown", "test", "kali", "github", "dev", "runner",
           "your name", "your_name", "john doe", "first last", "firstname lastname", "name surname"}
VENDOR_DOMAINS = {"microsoft.com", "elastic.co", "splunk.com", "cisco.com", "projectdiscovery.io"}

def is_bot(e, n):
    return e in BOT_MAIL or "[bot]" in e or bool(BOT_NAME.search(n))

def tz_hours(date):            # '2023-05-01T10:00:00+05:30' -> 5.5
    s = date[-6:]; sign = -1 if s[0] == "-" else 1
    return sign * (int(s[1:3]) + int(s[4:6]) / 60)

def region(hours_list):
    """Modal region of an author's commit offsets. Pure +00:00 is ambiguous (UTC-configured
    machines / CI) -> 'Unknown'. Real UK/Portugal users show +01:00 in summer (DST)."""
    if all(h == 0 for h in hours_list):
        return "Unknown"
    def bucket(h):
        if h <= -2: return "Americas"
        if h < 5:   return "EMEA"
        return "APAC"
    return collections.Counter(bucket(h) for h in hours_list).most_common(1)[0][0]

# ---------- read commits, drop bots & duplicates (--all contains cherry-picked copies) ----------
commits, seen = [], set()
for line in open("data/commits.jsonl"):
    c = json.loads(line)
    if is_bot(c["ae"], c["an"]):
        continue
    key = (c["repo"], c["ae"], c["date"], tuple(c["files"][:5]))
    if key in seen:
        continue
    seen.add(key); commits.append(c)

# ---------- identity resolution: union-find over e-mail and normalised name ----------
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b): parent[find(a)] = find(b)

for c in commits:
    e, n = "e:" + c["ae"], c["an"].strip().lower()
    find(e)
    m = re.match(r"(?:(\d+)\+)?([^@]+)@users\.noreply\.github\.com", c["ae"])
    if m:
        union(e, "l:" + m.group(2).lower())                  # GitHub login
        if m.group(1): union(e, "id:" + m.group(1))         # numeric id survives renames
        if n == m.group(2).lower(): union(e, "l:" + n)
    # merge on display name ONLY for full names (>=2 tokens): single first names such as
    # "daniel" collided different people and created a fake bridge (found & fixed in QA)
    if n and n not in GENERIC and len(n.split()) >= 2 and len(n) > 5: union(e, "n:" + n)

# manual mailmap (like git's .mailmap): verified same person, single-token name so not auto-merged
MAILMAP = {"sandeep@projectdiscovery.io": "8293321+ehsandeep@users.noreply.github.com"}
for a, b in MAILMAP.items(): union("e:" + a, "e:" + b)

def pid(c): return find("e:" + c["ae"])

# ---------- per-person attributes ----------
P = collections.defaultdict(lambda: dict(names=collections.Counter(), tz_local=[], tz_all=[],
                                         repos=collections.Counter(), commits=0, vendor=0, first=None))
for c in commits:
    p = P[pid(c)]
    p["names"][c["an"]] += 1; p["commits"] += 1; p["repos"][c["repo"]] += 1
    h = tz_hours(c["date"]); p["tz_all"].append(h)
    if c["ce"] != "noreply@github.com":            # committed locally -> tz = author's machine
        p["tz_local"].append(h)
    dom = c["ae"].split("@")[-1]
    if dom in VENDOR_DOMAINS or re.match(r"v-[a-z]", c["ae"]) or "-elastic@" in c["ae"]:
        p["vendor"] += 1
    p["first"] = min(p["first"] or c["date"], c["date"])

# ---------- co-editing edges ----------
file_authors = collections.defaultdict(set)      # (repo,file) -> people
for c in commits:
    if 0 < len(c["files"]) <= MAX_FILES_PER_COMMIT:
        for f in c["files"]:
            file_authors[(c["repo"], f)].add(pid(c))
W = collections.Counter()
for authors in file_authors.values():
    if 2 <= len(authors) <= 200:
        for a, b in itertools.combinations(sorted(authors), 2):
            W[(a, b)] += 1

G = nx.Graph()
for k, p in P.items():
    tz = p["tz_local"] or p["tz_all"]
    G.add_node(k, label=p["names"].most_common(1)[0][0], region=region(tz),
               affiliation="Vendor" if p["vendor"] / p["commits"] >= 0.5 else "Community",
               main_repo=p["repos"].most_common(1)[0][0], n_repos=len(p["repos"]),
               commits=p["commits"], tz_median=float(statistics.median(tz)), first=p["first"])
for (a, b), w in W.items():
    G.add_edge(a, b, weight=w)

# keep only nodes with a known colour (colour must be defined for every node)
unknown = [n for n, d in G.nodes(data=True) if d["region"] == "Unknown"]
stats = dict(commits_after_filter=len(commits), people=G.number_of_nodes(), unknown_region=len(unknown))
G.remove_nodes_from(unknown)
MAP = {n: f"u{i}" for i, n in enumerate(G.nodes())}
json.dump(MAP, open("data/pid_map.json", "w"))          # person-key -> node id (used by 05_feedback.py)
nx.relabel_nodes(G, MAP, copy=False)
# privacy: a few people have no display name, only an e-mail address -> publish an anonymous label
for n, d in G.nodes(data=True):
    if "@" in d["label"]:
        d["label"] = f"anon-{n}"
nx.write_graphml(G, "data/graph.graphml")
pd.DataFrame([dict(id=n, **d) for n, d in G.nodes(data=True)]).to_csv("data/nodes.csv", index=False)
pd.DataFrame([dict(u=u, v=v, **d) for u, v, d in G.edges(data=True)]).to_csv("data/edges.csv", index=False)
stats.update(nodes=G.number_of_nodes(), edges=G.number_of_edges())
json.dump(stats, open("data/build_stats.json", "w"), indent=1)
print(stats)
