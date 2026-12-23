"""The narrator: ONE storyteller (Kokoro, voice Michael) who reads each chapter in one go; the silences are cut in afterwards. Local, free, no internet.
   <kokoro python> audio/monologue.py <script.txt> <out.wav> <words.json> [--voice am_michael] [--speed 0.95]
script.txt:   # Alcatraz | June 1962        a new chapter: where | when (also the label on screen)
              Three men in here want out. [0.8]      a line and the silence after it, in seconds; no mark = the narrator's own short breath
              So the guard reaches through the bars... [0.4] and pushes. [!1.9]      [!] held breath, then THE DROP
              Three beds. [~]           [~] the next line waits for the strong beat (48 frames, 75 bpm)
Never speak lines apart and never give lines their own pitch: that sounds like a conversation instead of a story."""
import argparse, hashlib, json, os, re, subprocess, sys, warnings
import numpy as np
from scipy import signal
SR = 48000; BAR = 1.6; norm = lambda s: re.sub(r"[^\w]", "", s.lower())
def parse(txt):
    """[(where, when, [[word, stop or None]...])]"""
    out = []
    for q in txt.splitlines():
        q = q.strip()
        if q.startswith("#"): a, _, b = q[1:].partition("|"); out.append((a.strip(), b.strip(), []))
        elif q:
            for t in re.findall(r"\[[!~\d.]+\]|\S+", q):
                if t[0] == "[" and out[-1][2]: out[-1][2][-1][1] = t[1:-1]
                else: out[-1][2].append([t, None])
    return out
def master(x):
    f = lambda b, a, y: signal.lfilter(b, a, y)
    def peak(y, hz, q, db): A = 10 ** (db / 40); w = 2 * np.pi * hz / SR; al = np.sin(w) / 2 / q; return f([1 + al * A, -2 * np.cos(w), 1 - al * A], [1 + al / A, -2 * np.cos(w), 1 - al / A], y)
    x = signal.sosfilt(signal.butter(3, 55, "highpass", fs=SR, output="sos"), x); x = peak(peak(peak(x, 130, 0.9, 2.0), 350, 1.0, -2.0), 3200, 0.9, 2.0)
    e = np.sqrt(signal.sosfiltfilt(signal.butter(1, 9, "lowpass", fs=SR, output="sos"), x * x).clip(1e-9)); th = np.percentile(e[e > 1e-3], 60); return np.tanh(1.2 * x * (np.maximum(e, th) / th) ** -0.4 / np.abs(x).max())
def main():
    a = argparse.ArgumentParser(); a.add_argument("text"); a.add_argument("out"); a.add_argument("words"); a.add_argument("--voice", default="am_michael"); a.add_argument("--speed", type=float, default=1.1); a = a.parse_args(); warnings.filterwarnings("ignore")
    P = None; os.makedirs("out/voice", exist_ok=True); ch = parse(open(a.text, encoding="utf8").read()); out = [np.zeros(int(0.1 * SR))]; t = 0.1; words = []; labels = []; drop = None; hush = 0.0; pend = None
    for where, when, W in ch:
        labels.append([round(t, 3), where, when]); txt = " ".join(w for w, _ in W); keep = f"out/voice/{hashlib.md5(f'{a.voice} {a.speed} {txt}'.encode()).hexdigest()}.npz"
        if not os.path.exists(keep):  # each chapter is spoken once; another silence costs nothing
            if P is None: from kokoro import KPipeline; P = KPipeline(lang_code=a.voice[0], repo_id="hexgrad/Kokoro-82M")
            x, tok, base = [], [], 0.0
            for r in P(txt, voice=a.voice, speed=a.speed, split_pattern=None):
                y = r.audio.numpy().astype(np.float32); tok += [[norm(k.text), base + k.start_ts, base + k.end_ts] for k in r.tokens if norm(k.text) and k.start_ts is not None]; x.append(y); base += len(y) / 24000
            np.savez(keep, x=np.concatenate(x), tok=json.dumps(tok))
        z = np.load(keep); tok = json.loads(str(z["tok"])); x = signal.resample_poly(z["x"].astype(float), 2, 1); i = 0; T = []
        for w, _ in W:
            need, got, s, e = norm(w), "", None, None
            while i < len(tok) and len(got) < len(need): got += tok[i][0]; s = tok[i][1] if s is None else s; e = tok[i][2]; i += 1
            assert got == need, (w, got); T.append([s, e])
        lev = np.sqrt(signal.sosfiltfilt(signal.butter(1, 40, "lowpass", fs=SR, output="sos"), x * x).clip(0)); quiet = 0.02 * np.abs(x).max()
        # borders between phrases: cut where it is really quiet between two words
        cur = max(0, int((T[0][0] - 0.05) * SR)); first = 0
        for k, (w, stop) in enumerate(W):
            last = k == len(W) - 1
            if stop is None and not last: continue
            lo = int((T[k][1] - 0.06) * SR); hi = len(x) if last else int((T[k + 1][0] + 0.05) * SR); z = lev[lo:hi]; q = np.flatnonzero(z < quiet); a0 = lo + (int(q[0]) if len(q) else int(np.argmin(z))); b0 = lo + (int(q[-1]) if len(q) else int(np.argmin(z)))
            seg = x[cur: a0 + int(0.03 * SR)].copy(); n = int(0.008 * SR); seg[:n] *= np.linspace(0, 1, n); seg[-3 * n:] *= np.linspace(1, 0, 3 * n)
            for j in range(first, k + 1): words.append({"w": W[j][0], "a": round(t + T[j][0] - cur / SR, 3), "b": round(t + min(T[j][1], a0 / SR) - cur / SR, 3)})
            end = t + len(seg) / SR; stop = stop or "0.5"
            if stop[0] == "!": drop = round((end + float(stop[1:])) * 30); gap = drop / 30 + 2 * BAR - end
            elif stop[0] == "~": gap = drop / 30 + np.ceil((end + 0.2 - drop / 30) / BAR) * BAR - end
            else: gap = float(stop)
            if stop[0] in "!~": gap -= 0.02  # the word itself lands on the beat
            m = int(gap * SR); out += [seg, np.zeros(m)]; t = end + m / SR; hush += gap; first = k + 1; cur = max(a0, b0 - int(0.02 * SR)) if not last else 0
    y = master(np.concatenate(out)); y /= np.abs(y).max() * 1.12; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "-c:a", "pcm_s16le", a.out], input=y.astype(np.float32).tobytes(), check=True)
    json.dump(words, open(a.words, "w", encoding="utf8"), indent=0, ensure_ascii=False); json.dump({"drop": drop, "chapters": [[round(s * 30), p, q] for s, p, q in labels]}, open(a.words.replace("words", "timing"), "w", encoding="utf8"))
    d = words[-1]["b"]; print(f"ok: {len(words)} words, {d:.1f} s, {len(words) / d * 60:.0f} words a minute, written silence {hush:.1f} s ({hush / d * 100:.0f} %), drop at frame {drop} ({drop / 30 / d * 100:.0f} %)"); print(" ".join(f"{w['w']}@{round(w['a'] * 30)}" for w in words))
main()
