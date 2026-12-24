"""Look at the RENDERED video: is it really one take, and does something move all the time?

    python checkers/onetake_scan.py out/video_clean.mp4 [--no-loop] [--cuts 104,191,...]

A film with cuts (kit/shots.ts): give the planned cuts, which checks.ts prints. Only a jump that is NOT planned is then a fault.

CUT   = a frame that differs from its neighbour far more than the frames around it (a hard cut or a teleport).
STILL = the longest stretch without visible movement (limit 1.5 s).
Use the version WITHOUT captions: moving captions would hide a dead picture. Light flashes are listed apart: they change brightness, not shape.
"""
import subprocess, sys
import numpy as np
W, H, FPS = 108, 192, 30
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
z = (v - v.mean((1, 2), keepdims=True)) / (v.std((1, 2), keepdims=True) + 6)  # brightness and contrast taken out
raw_d = np.r_[0, np.abs(np.diff(v, axis=0)).mean((1, 2))]
d = np.r_[0, np.abs(np.diff(z, axis=0)).mean((1, 2))]
def match(a, b):  # best correlation over small shifts: a fast camera still matches itself, a cut does not
    best = -1.0
    for dy in range(-24, 25, 4):
        for dx in range(-24, 25, 4):
            p = a[24 + dy:H - 24 + dy:2, 24 + dx:W - 24 + dx:2]; q = b[24:H - 24:2, 24:W - 24:2]; p = p - p.mean(); q = q - q.mean()
            best = max(best, float((p * q).sum() / (np.sqrt((p * p).sum() * (q * q).sum()) + 1e-6)))
    return best
cuts = []
for i in range(2, len(v) - 2):
    around = np.median(np.r_[d[max(1, i - 6):i], d[i + 1:i + 7]])
    if d[i] > 0.28 and d[i] > 3.2 * around + 0.05 and match(v[i - 1], v[i]) < 0.6 and (np.abs(v[i] - v[i - 1]) > 8).mean() > 0.12: cuts.append(i)  # a lamp or a small screen that lights up is no jump
still = raw_d < 0.22; run = best = at = 0
for i in range(1, len(v)):
    run = run + 1 if still[i] else 0
    if run > best: best, at = run, i - run + 1
flash = [i for i in range(1, len(v)) if abs(v[i].mean() - v[i - 1].mean()) > 18]
plan = [int(x) for x in sys.argv[sys.argv.index("--cuts") + 1].split(",")] if "--cuts" in sys.argv else []
seen = [i for i in cuts if any(abs(i - p) <= 1 for p in plan)]; cuts = [i for i in cuts if i not in seen]
if plan: print(f"PLANNED: {len(plan)} cuts, {len(seen)} of them seen as a hard jump")
no_loop = "--no-loop" in sys.argv
loop = 0.0 if no_loop else float(np.abs(v[-1] - v[0]).mean())
print(f"VIDEO: {len(v)} frames, {len(v) / FPS:.1f} s")
print(f"CUTS: {len(cuts)}{' not planned' if plan else ''} {cuts[:20]} (limit 0) -> {'PASS' if not cuts else 'FAIL'}")
print(f"STILL: longest stretch without movement {best / FPS:.2f} s at frame {at} (limit 1.5) -> {'PASS' if best <= 45 else 'FAIL'}")
print(f"FLASHES: {len(flash)} frames with a sudden light change {flash[:20]} (info; keep below 3 per second)")
print(f"LOOP: difference last/first frame {loop:.1f} grey levels (goal < 12) -> {'PASS' if loop < 12 else 'FAIL'}")
sys.exit(1 if cuts or best > 45 or loop >= 12 else 0)
