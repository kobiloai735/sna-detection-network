#!/usr/bin/env bash
# Full pipeline: download the 5 repositories, extract commits, build the network,
# run every analysis, and check the results against the numbers in the thesis.
#
#   ./run_all.sh          download + extract (to show the process), then analyse the frozen
#                         snapshot of 9 Nov 2026 -> reproduces the thesis numbers exactly
#   ./run_all.sh --fresh  analyse the history as it is on GitHub today (numbers drift slightly,
#                         because upstream branches change after the snapshot)
#
# Needs git and Python 3.10+. About 10-20 minutes.
set -euo pipefail
cd "$(dirname "$0")"
MODE=snapshot; [ "${1:-}" = "--fresh" ] && MODE=fresh
SNAP=data/commits_snapshot_2026-11-09.jsonl.gz

step() { printf '\n\033[1;36m==> [%s] %s\033[0m\n' "$(date +%H:%M:%S)" "$*"; }

step "0/8  Installing Python requirements"
python3 -m pip install --quiet -r requirements.txt 2>/dev/null \
  || python3 -m pip install --quiet --break-system-packages -r requirements.txt
mkdir -p repos data fig

step "1/8  Downloading the 5 Git repositories (history only, no file contents)"
for r in Azure/Azure-Sentinel projectdiscovery/nuclei-templates SigmaHQ/sigma \
         elastic/detection-rules splunk/security_content; do
  name=$(basename "$r")
  if [ -d "repos/$name.git" ]; then echo "  $name: already downloaded"; continue; fi
  echo "  cloning $r ..."
  git clone --quiet --bare --filter=blob:none "https://github.com/$r" "repos/$name.git"
done
du -sh repos/*.git

step "2/8  Extracting commits (2021-01-01 .. ${SNA_UNTIL:-2026-11-09T21:00:00Z})"
python3 scripts/01_extract.py repos/*.git
python3 scripts/compare_snapshot.py data/commits.jsonl "$SNAP"
if [ "$MODE" = snapshot ]; then
  echo "  -> analysing the frozen thesis snapshot (run with --fresh to analyse today's data)"
  gunzip -c "$SNAP" > data/commits.jsonl
fi
echo "  commits to analyse: $(wc -l < data/commits.jsonl)"

step "3/8  Cleaning, merging identities, colouring nodes, building the graph"
python3 scripts/02_build_graph.py

step "4/8  Part 1: basic properties, small world, centrality, degree distribution"
python3 scripts/03_part1_analysis.py > /dev/null
python3 - <<'PY'
import json; b = json.load(open("data/part1.json"))["basic"]; s = json.load(open("data/part1.json"))["small_world"]
print(f"  giant component {b['giant_n']:,} nodes / {b['giant_m']:,} edges, diameter {b['diameter']}, "
      f"L = {b['avg_path_length']:.2f}, C = {b['avg_clustering']:.3f}, sigma = {s['sigma_er']:.1f} / {s['sigma_cfg']:.2f}")
PY

step "5/8  Part 2: assortativity, permutation tests, DC-SBM, robustness, diffusion"
python3 scripts/04_part2_models.py > /dev/null
python3 - <<'PY'
import json; p = json.load(open("data/part2.json")); a, r = p["assortativity"], p["robustness"]
print(f"  r = {a['r_observed']:.4f} (z = {a['z_global']:.1f}),  DC-SBM omega within project: "
      f"{min(v for d in p['dcsbm_omega_within_repo'].values() for v in d.values()):.2f}-"
      f"{max(v for d in p['dcsbm_omega_within_repo'].values() for v in d.values()):.2f}")
print(f"  after removing 10 brokers: {r['after10_betweenness']:.1%} in giant (random: {r['after10_random']:.1%})")
PY

step "6/8  Extra analyses: data facts, per-region networks, case study"
python3 scripts/05_feedback.py > /dev/null

step "7/8  Course extras: centralization, G(n,p), strong/weak ties; poster figures"
python3 scripts/07_course_extras.py > /dev/null
python3 scripts/06_poster.py > /dev/null
echo "  $(ls fig | wc -l) figures in fig/"

step "8/8  Checking results against the thesis"
if [ "$MODE" = snapshot ]; then
  python3 scripts/check_results.py
else
  python3 scripts/check_results.py || echo "  (fresh data: small differences from the thesis are expected)"
fi
