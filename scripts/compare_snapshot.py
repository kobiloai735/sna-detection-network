"""Compare the commits extracted today with the frozen snapshot used in the thesis (9 Nov 2026)."""
import json, gzip, collections, sys

def load(f):
    op = gzip.open if f.endswith(".gz") else open
    cnt, shas = collections.Counter(), set()
    with op(f, "rt") as fh:
        for line in fh:
            c = json.loads(line); cnt[c["repo"]] += 1; shas.add(c["sha"])
    return cnt, shas

now, s_now = load(sys.argv[1])
snap, s_snap = load(sys.argv[2])
print(f"  {'repository':20s} {'extracted today':>16s} {'thesis snapshot':>16s} {'diff':>7s}")
for r in sorted(snap):
    print(f"  {r:20s} {now[r]:16,d} {snap[r]:16,d} {now[r] - snap[r]:+7,d}")
print(f"  commits in both: {len(s_now & s_snap):,}  only today: {len(s_now - s_snap):,}  "
      f"only in snapshot (removed upstream since): {len(s_snap - s_now):,}")
