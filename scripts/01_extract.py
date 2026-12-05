"""Step 1 – extract commit history from bare git clones.
Window: 2021-01-01 .. SNA_UNTIL (default 2026-11-09T21:00:00Z = the snapshot used in the thesis).
Output: data/commits.jsonl  (one record per non-merge commit)
Code written with the help of an AI assistant (Claude) – declared per course integrity rules.
"""
import json, subprocess, sys, os
UNTIL = os.environ.get("SNA_UNTIL", "2026-11-09T21:00:00Z")

REPOS = sys.argv[1:]          # paths to bare clones
SEP, REC = "\x1f", "\x1e"
FMT = REC + SEP.join(["%H", "%ae", "%an", "%ad", "%ce", "%cn"])
out = open("data/commits.jsonl", "w")
for path in REPOS:
    repo = os.path.basename(path).replace(".git", "")
    log = subprocess.run(
        ["git", "-C", path, "log", "--all", "--since=2021-01-01", f"--until={UNTIL}", "--no-merges",
         "--date=iso-strict", f"--format={FMT}", "--name-only", "--no-renames"],
        capture_output=True, text=True, errors="replace").stdout
    n = 0
    for chunk in log.split(REC)[1:]:
        head, *files = chunk.split("\n")
        h, ae, an, ad, ce, cn = head.split(SEP)
        files = [f for f in files if f.strip()]
        out.write(json.dumps(dict(repo=repo, sha=h, ae=ae.lower(), an=an, date=ad,
                                  ce=ce.lower(), cn=cn, files=files)) + "\n")
        n += 1
    print(repo, n, "commits", file=sys.stderr)
