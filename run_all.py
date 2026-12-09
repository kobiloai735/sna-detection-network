"""Cross-platform version of run_all.sh (Windows / macOS / Linux).

    python run_all.py            download + extract (to show the process), then analyse the frozen
                                 snapshot of 9 Nov 2026 -> reproduces the thesis numbers exactly
    python run_all.py --fresh    analyse the history as it is on GitHub today
    python run_all.py --from 3   start from step 3 (skip download/extraction if already done)

Needs git and Python 3.10+.
"""
import argparse, datetime, gzip, json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
os.environ["PYTHONUTF8"] = "1"          # UTF-8 everywhere (Windows default code pages break on names)
PY = sys.executable
SNAP = os.path.join("data", "commits_snapshot_2026-11-09.jsonl.gz")
REPOS = ["Azure/Azure-Sentinel", "projectdiscovery/nuclei-templates", "SigmaHQ/sigma",
         "elastic/detection-rules", "splunk/security_content"]

ap = argparse.ArgumentParser()
ap.add_argument("--fresh", action="store_true", help="analyse today's GitHub data instead of the frozen snapshot")
ap.add_argument("--from", dest="start", type=int, default=0, help="first step to run (0-8)")
args = ap.parse_args()
T0 = time.time()

def step(n, text):
    print(f"\n==> [{datetime.datetime.now():%H:%M:%S}] {n}/8  {text}", flush=True)

def run(*cmd, quiet=False):
    t = time.time()
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL if quiet else None)
    if r.returncode != 0:
        sys.exit(f"\nFAILED: {' '.join(cmd)} (exit code {r.returncode})")
    print(f"    done in {time.time() - t:.0f} s", flush=True)

os.makedirs("repos", exist_ok=True); os.makedirs("data", exist_ok=True); os.makedirs("fig", exist_ok=True)

# Public copy: no frozen snapshot (it contains e-mail addresses). Re-run the analysis from the derived graph.
DERIVED = not os.path.exists(SNAP) and not args.fresh
if DERIVED:
    print("No frozen snapshot found: re-running the analysis from the derived graph in data/ (steps 4-8).\n"
          "Step 6 needs the raw commit log, which contains e-mail addresses; its committed results are kept.\n"
          "Use --fresh to rebuild everything from today's GitHub history instead.")
    args.start = max(args.start, 4)

if args.start <= 0:
    step(0, "Installing Python requirements")
    run(PY, "-m", "pip", "install", "--quiet", "-r", "requirements.txt")

if args.start <= 1:
    step(1, "Downloading the 5 Git repositories (history only, no file contents)")
    if not shutil.which("git"):
        sys.exit("git is not installed or not on PATH")
    for r in REPOS:
        dest = os.path.join("repos", r.split("/")[1] + ".git")
        if os.path.isdir(dest):
            print(f"  {r}: already downloaded"); continue
        print(f"  cloning {r} ...", flush=True)
        run("git", "clone", "--quiet", "--bare", "--filter=blob:none", f"https://github.com/{r}", dest)

if args.start <= 2:
    step(2, f"Extracting commits (2021-01-01 .. {os.environ.get('SNA_UNTIL', '2026-11-09T21:00:00Z')})")
    clones = sorted(os.path.join("repos", d) for d in os.listdir("repos") if d.endswith(".git"))
    run(PY, "scripts/01_extract.py", *clones)
    if os.path.exists(SNAP):
        run(PY, "scripts/compare_snapshot.py", os.path.join("data", "commits.jsonl"), SNAP)
    if not args.fresh:
        print("  -> analysing the frozen thesis snapshot (use --fresh to analyse today's data)")
        with gzip.open(SNAP, "rb") as src, open(os.path.join("data", "commits.jsonl"), "wb") as dst:
            shutil.copyfileobj(src, dst)

if args.start <= 3:
    step(3, "Cleaning, merging identities, colouring nodes, building the graph")
    run(PY, "scripts/02_build_graph.py")

if args.start <= 4:
    step(4, "Part 1: basic properties, small world, centrality, degree distribution (a few minutes)")
    run(PY, "scripts/03_part1_analysis.py", quiet=True)
    b = json.load(open("data/part1.json"))["basic"]
    print(f"  giant component {b['giant_n']:,} nodes / {b['giant_m']:,} edges, L = {b['avg_path_length']:.2f}, "
          f"C = {b['avg_clustering']:.3f}")

if args.start <= 5:
    step(5, "Part 2: assortativity, permutation tests, DC-SBM, robustness, diffusion")
    run(PY, "scripts/04_part2_models.py", quiet=True)
    a = json.load(open("data/part2.json"))["assortativity"]
    print(f"  r = {a['r_observed']:.4f} (z = {a['z_global']:.1f})")
    run(PY, "scripts/08_equivalence.py", quiet=True)
    e = json.load(open("data/equivalence.json"))
    print(f"  H4 equivalence (TOST, ±{e['margin']*100:.0f} pp): {'yes' if e['equivalent'] else 'no'}, "
          f"largest p = {e['max_p']:.4f}, smallest margin {e['min_equivalence_margin']*100:.2f} pp")

if args.start <= 6 and not DERIVED:
    step(6, "Extra analyses: data facts, per-region networks, case study")
    run(PY, "scripts/05_feedback.py", quiet=True)
elif DERIVED:
    step(6, "Extra analyses: skipped (needs the raw commit log); using data/feedback.json")

if args.start <= 7:
    step(7, "Course extras: centralization, G(n,p), strong/weak ties; poster figures")
    run(PY, "scripts/07_course_extras.py", quiet=True)
    run(PY, "scripts/06_poster.py", quiet=True)
    print(f"  {len(os.listdir('fig'))} figures in fig/")

step(8, "Checking results against the thesis")
r = subprocess.run([PY, "scripts/check_results.py"])
if r.returncode and args.fresh:
    print("  (fresh data: small differences from the thesis are expected)")
print(f"\nTotal time: {(time.time() - T0) / 60:.1f} min")
sys.exit(0 if (r.returncode == 0 or args.fresh) else 1)
