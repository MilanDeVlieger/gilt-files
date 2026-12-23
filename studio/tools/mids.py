"""python tools/mids.py <output of checks.ts> <part> <parts> [0.5]  -> one frame out of every shot, for tools/stills.mjs"""
import re, sys
q = re.findall(r"@(\d+)\+(\d+)", open(sys.argv[1], encoding="utf8").read()); k, n = int(sys.argv[2]), int(sys.argv[3]); a = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5; m = -(-len(q) // n)
print(",".join(str(int(int(f) + int(l) * a)) for f, l in q[k * m: (k + 1) * m]))
