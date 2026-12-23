"""Sound for a Gilt Files short, made in code (nothing downloaded, nothing to license): voice + effects + a quiet bed.

    python audio/score.py public/<name>/voice.mp3 out/<name>_cues.json public/<name>/mix.wav

The cues file is written by checks.ts from `sounds` and `bed` in scene.ts, so every sound sits on the frame of its movement.
Rules: the voice always wins; the bed ducks under speech; no sound on captions or on camera moves alone; every sound fades in and out (no clicks).
"""
import json, os, sys
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import SR, integrated, normalize, read_audio, stereo, true_peak, write_wav
from sound import pan_mono, place, soft_limit

R = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
N = lambda d: R.standard_normal(int(d * SR))
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, hz): return signal.sosfilt(signal.butter(2, hz, "lowpass", fs=SR, output="sos"), x)
def env(d, a, r): t = T(d); return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / r)
def hall(x, s=1.1, wet=0.25):
    ir = lp(N(s), 3800) * np.exp(-T(s) / (s / 5)); y = signal.fftconvolve(np.pad(x, (0, len(ir))), ir)[: len(x) + len(ir)]
    return np.pad(x, (0, len(ir))) + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
def sweep(a, b, d): f = np.geomspace(a, b, int(d * SR)); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def ring(freqs, d, r): t = T(d); return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t / (r / (1 + i * 0.5))) / (1 + i * 0.6) for i, f in enumerate(freqs)) * np.minimum(1, t / 0.002)
def grains(n, d, make):
    out = np.zeros(int((d + 1) * SR))
    for _ in range(n): g = make(); i = int(R.random() ** 1.3 * d * SR); out[i: i + len(g)] += g * (0.4 + 0.6 * R.random())
    return out
def ticks(n, gap, make):
    out = np.zeros(int((n * gap + 0.3) * SR))
    for q in range(n): g = make(); i = int(q * gap * SR); out[i: i + len(g)] += g
    return out
def swell(lo, hi, d, peak=0.55):
    t = T(d) / d; e = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.6); x = N(d); return (bp(x, lo, lo * 3) * (1 - e) + bp(x, hi / 3, hi) * e) * e
def step(hard=1.0): return lp(N(0.22), 380) * env(0.22, 0.004, 0.035) + 0.25 * hard * bp(N(0.22), 1500, 4200) * env(0.22, 0.003, 0.012)
def saw(f, d, det=0.0): return 2 * ((f * (1 + det * 1e-3) * T(d) + 0.37 * det) % 1) - 1
S = {
    "cloth": lambda: bp(N(0.5), 600, 3200) * env(0.5, 0.12, 0.1), "leaves": lambda: grains(26, 0.6, lambda: bp(N(0.05), 1800, 7000) * env(0.05, 0.004, 0.012)),
    "rewind": lambda: np.concatenate([swell(500, 5000, 0.9, 0.85), np.zeros(200)]), "whoosh": lambda: swell(180, 2400, 0.8), "rumble": lambda: lp(N(2.2), 110) * np.sin(np.pi * T(2.2) / 2.2) ** 1.5,
    "thud": lambda: hall(sweep(110, 42, 0.5) * env(0.5, 0.004, 0.12) + 0.3 * lp(N(0.5), 500) * env(0.5, 0.003, 0.04), 0.9, 0.2), "bolt": lambda: hall(ring([92, 311, 523, 1187], 0.9, 0.22) + 0.6 * lp(N(0.9), 900) * env(0.9, 0.002, 0.03), 1.6, 0.35),
    "ratchet": lambda: ticks(12, 0.06, lambda: ring([1650, 2710], 0.05, 0.008) * 0.6 + bp(N(0.05), 900, 3000) * env(0.05, 0.002, 0.008)),
    "lamp": lambda: np.concatenate([ring([2200, 3400], 0.1, 0.01), 0.35 * bp(np.sign(np.sin(2 * np.pi * 100 * T(1.0))), 180, 1200) * env(1.0, 0.05, 0.35)]), "beep": lambda: np.sin(2 * np.pi * 1320 * T(0.11)) * np.sin(np.pi * T(0.11) / 0.11) ** 0.6,
    "creak": lambda: hall(bp(np.sign(np.sin(2 * np.pi * np.cumsum(46 + 16 * np.sin(5 * T(1.3)) + 4 * lp(N(1.3), 8)) / SR)), 260, 1500) * np.sin(np.pi * T(1.3) / 1.3), 1.3, 0.4), "step": lambda: hall(step(), 0.7, 0.18), "run": lambda: hall(step(1.4), 0.7, 0.22),
    "shine": lambda: hall(ring([2637, 3951, 5274], 1.2, 0.35) * np.minimum(1, T(1.2) / 0.05), 1.2, 0.3), "powerdown": lambda: lp(sweep(420, 45, 0.7), 1500) * np.sin(np.pi * T(0.7) / 0.7) ** 0.5, "shake": lambda: grains(16, 0.45, lambda: ring([1900, 3100], 0.05, 0.008)),
    "spray": lambda: bp(N(0.9), 3000, 11000) * np.minimum(1, T(0.9) / 0.03) * np.minimum(1, (0.9 - T(0.9)) / 0.15), "tape": lambda: bp(N(0.5), 1200, 6000) * (0.4 + 0.6 * (np.sin(2 * np.pi * 70 * T(0.5)) > 0)) * np.sin(np.pi * T(0.5) / 0.5) ** 0.5,
    "boxes": lambda: hall(grains(34, 1.3, lambda: ring([R.uniform(260, 420), R.uniform(700, 1300)], 0.16, 0.03) + 0.6 * lp(N(0.16), 1400) * env(0.16, 0.002, 0.02)), 1.2, 0.25), "gems": lambda: grains(46, 0.9, lambda: ring([R.uniform(3200, 6800)], 0.09, 0.018)),
    "gold": lambda: hall(grains(8, 0.7, lambda: ring([R.uniform(900, 1300), R.uniform(2400, 3100)], 0.4, 0.07)), 0.9, 0.2), "paper": lambda: grains(34, 0.7, lambda: bp(N(0.07), 1400, 8000) * env(0.07, 0.006, 0.016)), "tick": lambda: ring([1500, 2300], 0.08, 0.014),
    "drip": lambda: hall(sweep(900, 1900, 0.06) * env(0.06, 0.003, 0.02), 1.4, 0.5), "breath": lambda: bp(N(1.5), 400, 2600) * (np.sin(np.pi * T(1.5) / 1.5) ** 2) * (1 - 0.8 * (np.abs(T(1.5) - 0.75) < 0.12)), "scrape": lambda: hall(bp(N(1.2), 700, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * T(1.2))) * np.sin(np.pi * T(1.2) / 1.2), 1.5, 0.5),
    "sting": lambda: hall(sum(saw(f, 1.1, d) for f, d in ((587, 0), (622, 2), (831, 5), (1175, 8))) * env(1.1, 0.01, 0.3) * (0.65 + 0.35 * np.sin(2 * np.pi * 55 * T(1.1))), 1.8, 0.4), "bell": lambda: hall(ring([293.7, 587, 883, 1245], 2.4, 0.9), 2.2, 0.45),
    "engine": lambda: lp(np.sign(np.sin(2 * np.pi * np.cumsum(np.interp(T(3.6), [0, 0.7, 1.0, 2.6, 3.6], [38, 92, 64, 104, 58])) / SR)) + 0.8 * N(3.6), 420) * np.sin(np.pi * np.clip(T(3.6) / 3.6, 0, 1)) ** 0.5,
    "siren": lambda: lp(np.concatenate([np.sin(2 * np.pi * f * T(0.45)) * np.sin(np.pi * T(0.45) / 0.45) ** 0.2 for f in (435, 580, 435, 580)]), 900) * np.sin(np.pi * T(1.8) / 1.8), "flash": lambda: np.concatenate([bp(N(0.05), 1500, 9000) * env(0.05, 0.002, 0.012), 0.12 * sweep(2500, 7800, 0.7) * np.sin(np.pi * T(0.7) / 0.7)]),
}

# ---- the music: one number, tension 0-1, drives everything -------------------------------------------------------------
D2 = 73.42
def note(semi, d=0.34, cut=700): return lp(saw(D2 * 2 ** (semi / 12), d) + saw(D2 * 2 ** (semi / 12), d, 4) + 0.6 * saw(D2 * 2 ** (semi / 12 - 1), d), cut) * env(d, 0.006, 0.09)
def add(buf, x, i, g=1.0):
    if 0 <= i < len(buf): k = min(len(x), len(buf) - i); buf[i: i + k] += x[:k] * g
def music(sc, n, fps):
    """sc = {tension: [[frame, 0-1]...], builds: [[from, to]...], hits: [frame...], silences: [[from, to]...], bpm}"""
    s = np.arange(n) / SR; ks = sc["tension"]; ten = np.interp(s * fps, [k[0] for k in ks], [k[1] for k in ks]); at = lambda q: float(ten[min(n - 1, max(0, int(q * SR)))]); step = 60 / sc.get("bpm", 96) / 4
    drone = lp(sum(np.sin(2 * np.pi * f * s + p) * (0.75 + 0.25 * np.sin(2 * np.pi * r * s + p)) for f, p, r in [(36.71, 0, 0.06), (73.42, 1, 0.07), (73.9, 2, 0.05), (110, 3, 0.11)]), 300); drone = (drone / 2.5 + 0.35 * lp(np.tanh(2.2 * drone), 900)) * (0.45 + 0.55 * ten)
    # ostinato: short low strings, always the same figure, brighter and denser as the tension rises; the E flat is the itch
    ost = np.zeros(n); dark = {q: note(q, cut=380) for q in (0, 1, 3, 7)}; light = {q: note(q, cut=1900) for q in (0, 1, 3, 7)}; fig = [0, 0, 7, 0, 3, 0, 0, 1, 0, 0, 7, 0, 3, 0, 1, 1]; j = 0
    while j * step < s[-1]:
        a = at(j * step); g = np.clip((a - 0.3) / 0.45, 0, 1)
        if g > 0 and (a > 0.62 or j % 2 == 0): q = fig[j % 16]; i = int(j * step * SR); acc = 1.0 if j % 4 == 0 else 0.62; add(ost, dark[q], i, g * acc * (1 - 0.6 * a)); add(ost, light[q], i, g * acc * a ** 2 * 0.9)
        j += 1
    # clock: tick / tock, twice as fast near the top
    clock = np.zeros(n); tick, tock = ring([2350, 3900], 0.06, 0.007), ring([1750, 2900], 0.06, 0.008); j = 0
    while j * step * 2 < s[-1]:
        a = at(j * step * 2)
        if a > 0.42 and (a > 0.72 or j % 2 == 0): add(clock, tick if (j if a > 0.72 else j // 2) % 2 == 0 else tock, int(j * step * 2 * SR), 0.4 + 0.6 * a)
        j += 1
    # heart: 60 beats a minute at rest, 125 at the top
    heart = np.zeros(n); q = 0.0; lub = np.tanh(3 * sweep(92, 46, 0.26) * env(0.26, 0.01, 0.07)) + 0.35 * bp(N(0.26), 160, 520) * env(0.26, 0.006, 0.03)  # overtones: a phone speaker plays nothing below ~200 Hz
    while q < s[-1]:
        a = at(q); per = 60 / (58 + 68 * a)
        if a > 0.25: add(heart, lub, int(q * SR), 0.35 + 0.65 * a); add(heart, lub, int((q + per * 0.3) * SR), 0.6 * (0.35 + 0.65 * a))
        q += per
    # strings: D, E flat, A flat rubbing against each other; trembling, and rough (55 Hz flutter) above 0.75
    trem = 0.7 + 0.3 * signal.sawtooth(2 * np.pi * 9.5 * s, 0.5); raw = sum(2 * ((f * s + 0.004 * np.sin(2 * np.pi * v * s)) % 1) - 1 for f, v in ((293.7, 4.7), (294.9, 5.3), (311.1, 5.1), (415.3, 4.9), (587.3, 5.6), (622.3, 5.9)))
    rough = 1 - 0.45 * np.clip((ten - 0.75) / 0.2, 0, 1) * (0.5 + 0.5 * np.sin(2 * np.pi * 55 * s)); strings = (lp(raw, 700) * (1 - ten) + lp(raw, 2600) * ten * 0.8) * trem * rough * np.clip((ten - 0.35) / 0.6, 0, 1) ** 1.6
    # builds: endless rising tone + noise that comes closer, cut off on its last frame
    rise = np.zeros(n)
    for f0, f1 in sc.get("builds", []):
        d = (f1 - f0) / fps; x = T(d) / d; glide = np.zeros(len(x))
        for o in range(6): pos = (o + x * 1.25) % 6; f = 55 * 2 ** pos; glide += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-((pos - 3) ** 2) / 2.2)
        y = (glide + 0.55 * bp(N(d)[: len(x)], 500, 6000)) * x ** 2.4; y[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR)); add(rise, y, int(f0 / fps * SR))
    hit = np.zeros(n); d = 2.6; braam = np.tanh(1.6 * lp(sum(saw(f, d, k) for f, k in ((36.7, 0), (36.7, 7), (73.4, 3), (73.4, 11), (110, 5))), 620)) * env(d, 0.02, 0.75) + 1.3 * sweep(95, 29, d) * env(d, 0.006, 0.6)
    for f in sc.get("hits", []): add(hit, braam, int(f / fps * SR))
    unit = lambda x, g: x / (np.sqrt(np.mean(x[np.abs(x) > 1e-5] ** 2)) + 1e-9) * g if np.any(x) else x
    m = unit(drone, 0.55) + unit(ost, 0.62) + unit(clock, 0.16) + unit(heart, 0.5) + unit(strings, 0.42) + unit(rise, 0.5) + unit(hit, 0.85)
    wide = signal.fftconvolve(m - unit(drone, 0.55) - unit(heart, 0.5), lp(N(1.6), 3000) * np.exp(-T(1.6) / 0.35) * 0.02)[:n]; g = 0.35 + 0.65 * ten; out = np.stack([m + 0.5 * wide, m + 0.5 * np.roll(wide, 480)]) * g
    gate = np.ones(n)
    for f0, f1 in [q[:2] for q in sc.get("silences", [])]: i, k = int(f0 / fps * SR), int(f1 / fps * SR); e = int(0.05 * SR); gate[max(0, i - e): i] *= np.linspace(1, 0.0, min(e, i)); gate[i:k] = 0; r = int(0.35 * SR); gate[k: k + r] *= np.linspace(0, 1, r)[: len(gate[k: k + r])]
    keep = np.zeros(n)
    for q in sc.get("silences", []):
        if len(q) > 2 and q[2]: i, k = int(q[0] / fps * SR), int(q[1] / fps * SR); keep[i:k] = np.minimum(1, np.minimum(np.arange(k - i), np.arange(k - i)[::-1]) / 960)[: len(keep[i:k])]
    return out * gate + unit(heart, 0.75) * keep * 0.95, ten, gate

def main(voice, cues, out):
    c = json.load(open(cues)); fps = c["fps"]; n = int(c["frames"] / fps * SR); t = np.arange(n) / SR * fps
    v, _ = read_audio(voice); v = stereo(v); v = np.pad(v, ((0, 0), (0, max(0, n - v.shape[1]))))[:, :n]; ref = integrated(v); fx = np.zeros_like(v)
    for q in c["sounds"]:
        f, name, db = q[:3]; pan = q[3] if len(q) > 3 else 0
        if name not in S: raise SystemExit(f"unknown sound '{name}'; choose from: {', '.join(S)}")
        x = S[name](); k = min(len(x) // 4, int(0.02 * SR)); x[:k // 8 + 1] *= np.linspace(0, 1, k // 8 + 1); x[-k:] *= np.linspace(1, 0, k)
        x = np.pad(x, (0, max(0, int(0.45 * SR) - len(x)))); place(fx, pan_mono(normalize(x, ref + db, "momentary"), pan), f / fps)
    sc = c["score"]; mus, ten, gate = music(sc, n, fps); mus = normalize(mus, ref + sc.get("level", -9)); s = np.arange(n) / SR
    wk = sc.get("wind", [[0, 0]]); wind = bp(R.standard_normal(n), 160, 700) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * s)) * np.interp(t, [k[0] for k in wk], [k[1] for k in wk]); wind = normalize(wind, ref - 21) if np.any(wind) else wind
    env_v = np.sqrt(np.maximum(0, signal.sosfiltfilt(signal.butter(2, 3, "lowpass", fs=SR, output="sos"), v.mean(0) ** 2))); talk = np.clip(env_v / (np.percentile(env_v, 80) + 1e-9), 0, 1); mus = mus * (1 - 0.52 * talk); mix = v + fx + mus + stereo(wind)
    e = int(0.05 * SR); mix[:, :e // 10] *= np.linspace(0, 1, e // 10); mix[:, -e:] *= np.linspace(1, 0, e)
    for _ in range(4): mix = soft_limit(normalize(mix, -14), -2.0)
    write_wav(out, mix); ok = True
    def say(name, good, msg):
        nonlocal ok; ok &= bool(good); print(f"{name}: {msg} -> {'PASS' if good else 'FAIL'}")
    I, P = integrated(mix), true_peak(mix); say("SOUND", abs(I + 14) < 1 and P <= -1, f"{n / SR:.2f} s, {I:.1f} LUFS (goal -14), true peak {P:.1f} dBTP (at most -1), {len(c['sounds'])} effects")
    # is the tension really in the sound, and is the voice still on top?
    hop = SR // 10; pw = lambda x: np.array([np.mean(x[:, i: i + 4 * hop] ** 2) for i in range(0, n - 4 * hop, hop)]); L = lambda x: 10 * np.log10(pw(x) + 1e-9); lv, lm, lb = L(v), L(mus), L(mus + fx); tt = ten[2 * hop: n - 2 * hop: hop][: len(lm)]; gg = gate[2 * hop: n - 2 * hop: hop][: len(lm)]; sp = lv > np.percentile(lv, 40)
    gap = float(np.median((lv - lb)[sp])); say("VOICE ON TOP", gap >= 6, f"voice {gap:.1f} dB above music and effects while speaking (at least 6)")
    src = L(mus / (1 - 0.52 * talk)); w = np.ones(15) / 15; sm = lambda x: np.convolve(x, w, "same"); keep = np.convolve(gg, np.ones(21) / 21, "same") > 0.99; r = float(np.corrcoef(sm(src)[keep], sm(tt)[keep])[0, 1]); say("CURVE", r >= 0.7, f"music follows the tension curve, correlation {r:.2f} (at least 0.7)")
    hp = signal.butter(3, 250, "highpass", fs=SR, output="sos"); ph = integrated(signal.sosfilt(hp, mus)) - integrated(mus); say("PHONE", ph >= -9, f"music above 250 Hz is {ph:.1f} LU against the full music (at least -9): still there on a phone speaker")
    k = sc["tension"]; vals = [q[1] for q in k]; top = k[int(np.argmax(vals))][0] / c["frames"]; swings = sum(1 for a, b in zip(vals, vals[1:]) if abs(a - b) >= 0.25); say("SHAPE", max(vals) >= 0.9 and min(vals[1:-1]) <= 0.35 and swings >= 4 and 0.4 <= top <= 0.85, f"low {min(vals):.2f}, high {max(vals):.2f} at {top * 100:.0f} % of the film (40-85), {swings} clear rises or falls (at least 4)")
    sl = [(q[1] - q[0]) / fps for q in sc.get("silences", [])]; say("SILENCE", 1 <= len(sl) <= 4 and all(0.3 <= x <= 2.5 for x in sl), f"{len(sl)} music stops of {', '.join(f'{x:.1f}' for x in sl)} s (1-4, each 0.3-2.5 s)")
    say("BUILDS", len(sc["builds"]) >= 2 and all(1.2 <= (b - a) / fps <= 9 for a, b in sc["builds"]), f"{len(sc['builds'])} rising builds, {len(sc['hits'])} hits")
    print("RESULT:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main(*sys.argv[1:4])
