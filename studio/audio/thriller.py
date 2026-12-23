"""Score + effects for a slow thriller with ONE drop, all made in code.
   python audio/thriller.py <voice.wav> <cues.json> <mix.wav>
cues.json (written by checks.ts): {frames, fps, drop, sounds: [[frame, name, dB against the voice, pan]], score: {pulse, dread, hush, bars, level}}
   pulse = frame the low pulse starts · dread = frame strings and riser start · hush = frame everything stops · drop = the bang · bars = length of the drop part (96 frames each at 75 bpm)
   optional, so no two films share a tune: shift (semitones), roots [4], chords [4 x 4 midi notes], line [piano notes]
Story of the sound: cold drone -> pulse -> strings that rub -> riser -> NOTHING -> drop (half-time drums, 808, brass) -> cut -> lonely piano."""
import json, os, sys
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import SR, integrated, normalize, read_audio, stereo, true_peak, write_wav
from sound import pan_mono, place, soft_limit
from score import N, R, T, bp, env, grains, hall, lp, ring, saw, swell, sweep, ticks
hp = lambda x, hz: signal.sosfilt(signal.butter(2, hz, "highpass", fs=SR, output="sos"), x)
def room(x, s=2.6, wet=0.5, bright=3000, dark=140):
    """stereo hall with a tail that goes dull, as large stone rooms do"""
    x = np.atleast_2d(x); n = x.shape[1] + int(s * SR); out = np.zeros((2, n)); r = np.random.default_rng(11)
    for c in range(2):
        d = x[min(c, len(x) - 1)]; k = r.standard_normal(int(s * SR)); a = np.arange(len(k)) / SR; ir = hp(lp(k, bright) * np.exp(-a / (s / 9)) + lp(k, bright / 4) * np.exp(-a / (s / 5)), dark); ir[: int(0.022 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2)); w = signal.fftconvolve(d, ir); out[c, : len(d)] += d; out[c, : len(w)] += wet * w[:n]
    return out
def many(parts):
    """[(sound, start in s, loudness)] -> one sound"""
    out = np.zeros(max(int(o * SR) + len(x) for x, o, _ in parts))
    for x, o, g in parts: i = int(o * SR); out[i: i + len(x)] += x * g
    return out
def crack(d=0.12, r=0.012): return N(d) * env(d, 0.0008, r)
def wob(f, d, depth, rate): return np.sin(2 * np.pi * np.cumsum(f * (1 + depth * np.sin(2 * np.pi * rate * T(d)))) / SR)
def body(freqs, d, r, bend=0.0): t = T(d); return sum(np.sin(2 * np.pi * f * (t + bend * np.exp(-t / 0.05))) * np.exp(-t / (r * (freqs[0] / f) ** 0.6)) / (1 + 0.35 * i) for i, f in enumerate(freqs)) * np.minimum(1, t / 0.0015)
def heel(p, wetg=0.4): return room(0.9 * sweep(190 * p, 62 * p, 0.3) * env(0.3, 0.002, 0.035) + 0.7 * bp(N(0.3), 900 * p, 3600 * p) * env(0.3, 0.001, 0.009) + 0.25 * np.roll(bp(N(0.3), 500 * p, 2200 * p) * env(0.3, 0.004, 0.03), int(0.07 * SR)), 2.2, wetg)
def splash(p): return room(0.7 * lp(N(0.7), 420) * env(0.7, 0.004, 0.05) + 0.6 * bp(N(0.7), 1400 * p, 6800) * env(0.7, 0.012, 0.07) + 0.35 * grains(14, 0.4, lambda: sweep(700 * p, 1900 * p, 0.05) * env(0.05, 0.004, 0.014))[: int(0.7 * SR)], 2.4, 0.5)
def air(lo, hi, d, shape): return bp(N(d), lo, hi) * np.interp(T(d) / d, *zip(*shape))
def rip(d): t = T(d); rate = np.interp(t, [0, d], [55, 140]); g = (signal.sawtooth(2 * np.pi * np.cumsum(rate) / SR) * 0.5 + 0.5) ** 2; return (bp(N(d), 1300, 9000) * (0.25 + g) + 0.4 * bp(N(d), 350, 900) * g) * np.interp(t, [0, 0.03, d - 0.05, d], [0, 1, 0.8, 0])
FX = {
 "sub_boom": lambda: room(np.tanh(2.4 * sweep(88, 30, 2.6) * env(2.6, 0.004, 0.7)) + 0.3 * lp(crack(2.6, 0.05), 900), 3.2, 0.4), "sensor_hum": lambda: room(sum(np.sin(2 * np.pi * 100 * k * T(3.0)) / k ** 0.8 for k in (1, 2, 3, 5, 8)) * (0.35 + 0.65 * np.maximum(0, np.sin(2 * np.pi * T(3.0) * 30 / 56.5)) ** 2) * np.sin(np.pi * T(3.0) / 3.0) ** 0.4, 1.4, 0.3),
 "frozen_breath": lambda: room(air(450, 2600, 1.7, [(0, 0), (0.35, 1), (0.42, 0.05), (0.55, 0.05), (0.75, 0.6), (1, 0)]) + 0.5 * air(180, 520, 1.7, [(0, 0), (0.35, 0.4), (0.5, 0), (0.75, 0.7), (1, 0)]), 1.6, 0.3), "steel_groan": lambda: room(sum(wob(f, 3.4, 0.012, 0.7 + i * 0.31) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.9 + i * 0.4) * T(3.4))) / (i + 1) ** 0.5 for i, f in enumerate((61, 97, 163, 241, 389, 611))) * np.sin(np.pi * T(3.4) / 3.4) ** 1.4 + 0.12 * bp(N(3.4), 300, 1400) * np.sin(np.pi * T(3.4) / 3.4) ** 3, 3.6, 0.7),
 "lock_pins": lambda: room(np.concatenate([np.pad(body([f, f * 2.7, f * 4.1], 0.12, 0.02) + 0.5 * bp(crack(0.12, 0.004), 1500, 8000), (0, int(g * SR))) for f, g in ((610, 0.05), (540, 0.1), (690, 0.03), (470, 0.2), (380, 0.1))]), 2.4, 0.45), "heel_near": lambda: heel(1.0), "heel_far": lambda: heel(0.86, 0.55), "heel_last": lambda: heel(1.09, 0.5),
 "glass_glint": lambda: room(body([2793, 4186, 5588, 7459], 1.4, 0.45) * np.minimum(1, T(1.4) / 0.09) + 0.05 * hp(N(1.4), 6000) * env(1.4, 0.1, 0.2), 3, 0.6), "can_rattle": lambda: room(np.concatenate([np.pad((body([1480 * p, 2330 * p, 3910 * p], 0.09, 0.016) + 0.4 * bp(crack(0.09, 0.005), 2000, 7000)) * g, (0, int(w * SR))) for p, g, w in ((1, 1, 0.03), (1.06, 0.6, 0.075), (0.95, 0.95, 0.02), (1.02, 0.5, 0.1), (0.98, 0.8, 0.04), (1.05, 0.45, 0.05))]), 1.1, 0.2),
 "aerosol": lambda: room((bp(N(1.7), 2600, 13000) + 0.25 * bp(N(1.7), 500, 1500)) * np.interp(T(1.7), [0, 0.02, 0.1, 1.45, 1.52, 1.7], [0, 1, 0.72, 0.8, 0.12, 0]) * (1 + 0.12 * lp(N(1.7), 30) * 8), 1.5, 0.22), "vault_opens": lambda: room(np.tanh(3 * lp(N(3.0), 95) * 6) * np.sin(np.pi * T(3.0) / 3.0) ** 1.2 * 0.8 + np.pad(body([58, 91, 147, 233, 371], 1.6, 0.4), (int(0.2 * SR), int(1.2 * SR))), 3.8, 0.7),
 "water_left": lambda: splash(1.0), "water_right": lambda: splash(0.84), "water_deep": lambda: splash(0.7), "mask_breath": lambda: bp(air(250, 1500, 2.4, [(0, 0), (0.18, 0.9), (0.4, 0.7), (0.46, 0), (0.55, 0), (0.7, 1), (1, 0)]) + 0.35 * air(1500, 5200, 2.4, [(0, 0), (0.2, 1), (0.44, 0.2), (0.46, 0), (1, 0)]), 200, 4200), "relay_flicker": lambda: room(np.concatenate([bp(np.sign(np.sin(2 * np.pi * 120 * T(d))), 300, 5000) * np.minimum(1, T(d) / 0.002) * g for d, g in ((0.09, 1), (0.05, 0), (0.05, 0.7), (0.33, 0), (0.2, 0.9))]) , 1.4, 0.3),
 "tape_rip": lambda: room(rip(0.95), 1.3, 0.18), "torch_click": lambda: room(np.concatenate([body([2100, 3300], 0.05, 0.006) + bp(crack(0.05, 0.003), 1500, 9000), 0.7 * body([1700, 2900], 0.12, 0.007)]), 1.8, 0.35), "pick_scrape": lambda: room(sum(bp(N(1.5), f, f * 1.12) for f in (1750, 2920, 4430)) * (0.3 + 0.7 * (np.abs(np.sin(2 * np.pi * (7 + 5 * T(1.5)) * T(1.5))) ** 6)) * np.sin(np.pi * T(1.5) / 1.5) ** 0.5, 1.5, 0.28),
 "sensor_wakes": lambda: room(np.tanh(1.5 * sweep(140, 880, 1.6)) * (T(1.6) / 1.6) ** 2.2 * (0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(np.linspace(7, 26, int(1.6 * SR))) / SR)), 1.0, 0.25), "one_heartbeat": lambda: many([(np.tanh(3.5 * sweep(96 * p, 41, 0.4) * env(0.4, 0.012, 0.085)) * g + 0.3 * g * bp(N(0.4), 140, 420) * env(0.4, 0.008, 0.03), o, 1) for p, g, o in ((1, 1, 0), (0.88, 0.75, 0.33))]), "last_pin": lambda: body([1240, 2890, 4600], 0.2, 0.02) + 0.5 * bp(crack(0.2, 0.004), 1800, 9000),
 "LOCK_BREAKS": lambda: room(1.5 * np.tanh(2 * sweep(150, 34, 2.2) * env(2.2, 0.001, 0.5)) + 0.9 * body([187, 311, 523, 877, 1433, 2371], 2.2, 0.5, 0.004) + 1.1 * hp(crack(2.2, 0.03), 700) + 0.5 * bp(N(2.2), 300, 5000) * env(2.2, 0.002, 0.16), 4.0, 0.65), "gem_burst": lambda: room(grains(150, 1.7, lambda: body([R.uniform(3000, 7600)], 0.16, R.uniform(0.012, 0.04))), 2.6, 0.4), "gem_rain": lambda: room(grains(110, 1.2, lambda: body([R.uniform(2300, 5200), R.uniform(5600, 9000)], 0.12, 0.015) + 0.2 * bp(crack(0.12, 0.003), 2000, 9000)), 1.6, 0.28),
 "gold_bars": lambda: room(many([(body([f, f * 2.31, f * 3.77, f * 5.2], 0.9, 0.13) + 0.8 * lp(crack(0.9, 0.012), 700), o, g) for f, o, g in ((410, 0.02, 1), (365, 0.3, 0.8), (448, 0.47, 0.7), (392, 0.85, 0.5))]), 2.2, 0.35), "banknotes": lambda: grains(60, 1.3, lambda: bp(N(0.11), R.uniform(700, 1600), R.uniform(4000, 9000)) * np.sin(np.pi * T(0.11) / 0.11) ** 2) * 1.0, "doors_burst": lambda: room(grains(30, 1.3, lambda: body([R.uniform(150, 260), R.uniform(420, 900), R.uniform(1200, 2100)], 0.3, 0.045) + 0.7 * lp(crack(0.3, 0.014), 1800)), 2.4, 0.42),
 "suck_out": lambda: (swell(200, 5200, 1.2, 0.93)), "running": lambda: room(many([(lp(N(0.25), 480) * env(0.25, 0.002, 0.03) + 0.4 * bp(N(0.25), 1200, 5000) * env(0.25, 0.002, 0.014), o, 1) for o in (0, 0.33, 0.68, 1.0, 1.36)]), 2.6, 0.55), "one_gem_rolls": lambda: room(many([(body([4300 * (1 + 0.02 * i), 6900], 0.1, 0.02), o, 0.85 ** i) for i, o in enumerate(np.cumsum([0, .42, .3, .22, .16, .12, .09, .07, .06, .05, .04, .04]))]), 3.4, 0.7),
 "night_wind": lambda: room(sum(bp(N(5.0), f, f * 1.5) * (0.5 + 0.5 * np.sin(2 * np.pi * r * T(5.0) + i)) for i, (f, r) in enumerate(((260, 0.21), (520, 0.33), (980, 0.27)))) * np.sin(np.pi * T(5.0) / 5.0) ** 0.7, 2, 0.3), "bag_lands": lambda: room(sweep(120, 45, 0.6) * env(0.6, 0.004, 0.08) + 0.5 * lp(N(0.6), 900) * env(0.6, 0.006, 0.06) + 0.45 * grains(20, 0.35, lambda: bp(N(0.06), 1500, 7000) * env(0.06, 0.004, 0.014))[: int(0.6 * SR)], 0.8, 0.12), "far_siren": lambda: room(lp(np.concatenate([np.sin(2 * np.pi * f * T(0.55)) * np.sin(np.pi * T(0.55) / 0.55) ** 0.15 for f in (440, 587, 440, 587, 440)]), 1100) * np.sin(np.pi * T(2.75) / 2.75), 3.6, 1.1),
 "evidence_photo": lambda: room(np.concatenate([bp(crack(0.045, 0.004), 1200, 9000), np.zeros(int(0.05 * SR)), 0.7 * bp(crack(0.08, 0.01), 800, 6000), 0.1 * sweep(3000, 9000, 0.9) * np.sin(np.pi * T(0.9) / 0.9)]), 1, 0.15), "handcuffs": lambda: room(np.concatenate([ticks(9, 0.035, lambda: body([2600, 4300], 0.03, 0.005)), body([1350, 2980, 4720], 0.5, 0.06) + 0.8 * bp(crack(0.5, 0.006), 900, 8000)]), 2.6, 0.5), "last_stone": lambda: room(body([1174.7, 2349, 3520, 5274], 3.4, 1.3) * np.minimum(1, T(3.4) / 0.25), 4, 0.8), "final_boom": lambda: room(np.tanh(2 * sweep(72, 27, 3.0) * env(3.0, 0.006, 0.8)) + 0.25 * lp(crack(3.0, 0.09), 500), 3.5, 0.5),
}
FX.update({  # prison, water, plaster
 "hair_brush": lambda: room(air(3200, 9500, 1.1, [(0, 0), (0.2, 1), (0.45, 0.15), (0.65, 0.8), (1, 0)]), 1, 0.15), "corridor_tone": lambda: room(sum(wob(f, 3.6, 0.004, 0.3) / (i + 1) for i, f in enumerate((82, 123, 207, 311))) * np.sin(np.pi * T(3.6) / 3.6) + 0.2 * bp(N(3.6), 200, 700) * np.sin(np.pi * T(3.6) / 3.6), 4, 0.9),
 "foghorn": lambda: room(np.tanh(1.6 * sum(np.sin(2 * np.pi * f * T(2.6)) for f in (87.3, 110.4, 174.8, 262))) * np.interp(T(2.6), [0, 0.3, 2.0, 2.6], [0, 1, 0.9, 0]), 4.5, 1.2), "bars_grip": lambda: room(body([233, 611, 1187, 2090], 0.8, 0.12) * 0.6 + 0.5 * bp(N(0.8), 400, 1800) * env(0.8, 0.02, 0.05), 2.4, 0.5),
 "spoon_scrape": lambda: room(np.concatenate([bp(N(d), f, f * 2.4) * (0.4 + 0.6 * np.abs(lp(N(d), 60)) * 9) * np.sin(np.pi * T(d) / d) ** 0.6 * g for d, f, g in ((0.26, 1900, 1), (0.1, 900, 0.05), (0.3, 1700, 0.9), (0.13, 900, 0.05), (0.24, 2150, 1))]), 1.0, 0.2), "grit_falls": lambda: room(grains(70, 0.9, lambda: body([R.uniform(900, 2600)], 0.05, 0.005) + 0.5 * bp(crack(0.05, 0.003), 800, 6000)), 1.2, 0.25),
 "pipe_drip": lambda: room(many([(sweep(900 * p, 2100 * p, 0.09) * env(0.09, 0.002, 0.02), o, g) for p, o, g in ((1, 0, 1), (1.12, 0.9, 0.7))]), 3.6, 1.3), "climb": lambda: room(many([(body([f, f * 2.6, f * 4.4], 0.5, 0.08) + 0.4 * lp(crack(0.5, 0.02), 900), o, g) for f, o, g in ((160, 0, 1), (143, 0.75, 0.8), (171, 1.5, 0.9))]), 3.6, 0.8),
 "keys": lambda: room(grains(26, 1.2, lambda: body([R.uniform(2600, 5200), R.uniform(5500, 8200)], 0.12, 0.018)), 2.2, 0.45), "pillow": lambda: lp(N(0.7), 900) * env(0.7, 0.03, 0.12) + 0.5 * bp(N(0.7), 1200, 4200) * env(0.7, 0.06, 0.09), "lights_die": lambda: room(many([(body([92, 187, 371], 0.7, 0.12) + 0.9 * lp(crack(0.7, 0.02), 1600), o, 1) for o in (0, 0.6)]), 4.0, 0.8),
 "crawl": lambda: room(many([(bp(N(0.45), 250, 1900) * np.sin(np.pi * T(0.45) / 0.45) ** 1.5, o, g) for o, g in ((0, 1), (0.6, 0.7), (1.15, 0.9))]), 1.4, 0.3), "boot_one": lambda: heel(0.72, 0.5), "boot_two": lambda: heel(0.66, 0.55), "boot_stop": lambda: heel(0.6, 0.6), "boot_away": lambda: heel(0.55, 1.0),
 "torch_on_face": lambda: swell(900, 5200, 0.9, 0.8) * 0.6, "morning_hum": lambda: room(sum(np.sin(2 * np.pi * 120 * k * T(2.4)) / k for k in (1, 2, 3, 4, 6)) * np.interp(T(2.4), [0, 0.02, 0.1, 0.14, 0.3, 2.0, 2.4], [0, 1, 0.1, 0.9, 0.55, 0.4, 0]), 1.6, 0.4),
 "bell_rings": lambda: room(sum(np.pad(body([1180, 2790, 4480, 6300], 1.3, 0.22) + 0.3 * hp(crack(1.3, 0.002), 3000), (int(i * 0.055 * SR), 0))[: int(1.3 * SR)] for i in range(14)), 2.8, 0.5), "sleeve_on_iron": lambda: room(bp(N(1.0), 700, 3800) * np.sin(np.pi * T(1.0)) ** 2 + 0.3 * body([311, 877], 1.0, 0.09), 1.6, 0.3), "finger_push": lambda: many([(body([310, 700], 0.12, 0.014) + 0.5 * lp(crack(0.12, 0.006), 1400), 0, 1)]), "head_slides": lambda: bp(N(0.5), 300, 2600) * np.interp(T(0.5), [0, 0.35, 0.5], [0, 1, 0]),
 "HEAD_HITS": lambda: room(1.5 * np.tanh(2.4 * sweep(140, 33, 2.4) * env(2.4, 0.001, 0.5)) + 1.2 * body([148, 263, 418, 705, 1130], 2.4, 0.09, 0.003) + 1.2 * bp(crack(2.4, 0.02), 350, 5200) + 0.7 * bp(N(2.4), 600, 6000) * env(2.4, 0.002, 0.11), 4.0, 0.6), "plaster_bits": lambda: room(grains(120, 1.5, lambda: body([R.uniform(1300, 4200)], 0.06, R.uniform(0.003, 0.01)) + 0.4 * bp(crack(0.06, 0.003), 1500, 9000)), 1.8, 0.3), "head_rolls": lambda: room(many([(lp(crack(0.3, 0.03), 900) + 0.5 * body([190, 410], 0.3, 0.03), o, 0.8 ** i) for i, o in enumerate((0, 0.34, 0.6, 0.8, 0.95, 1.06, 1.15))]), 2.2, 0.4),
 "blankets_off": lambda: room(air(250, 4200, 0.9, [(0, 0), (0.12, 1), (0.4, 0.3), (1, 0)]) + 0.5 * lp(crack(0.9, 0.05), 500), 1.6, 0.35), "hole_wind": lambda: room(bp(N(1.8), 240, 620) * np.sin(np.pi * T(1.8) / 1.8) + 0.3 * wob(330, 1.8, 0.03, 1.4) * np.sin(np.pi * T(1.8) / 1.8) ** 2, 3, 0.7), "prison_siren": lambda: room(lp(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(420 + 260 * np.sin(np.pi * T(3.2) / 3.2) ** 0.7) / SR)), 1900) * np.sin(np.pi * T(3.2) / 3.2) ** 0.5, 4, 0.9),
 "oars": lambda: room(many([(0.7 * lp(N(0.8), 700) * env(0.8, 0.08, 0.12) + 0.6 * bp(N(0.8), 1200, 5200) * env(0.8, 0.12, 0.1), o, g) for o, g in ((0, 1), (1.3, 0.8))]), 1.0, 0.15), "file_thump": lambda: room(lp(crack(0.5, 0.05), 800) + 0.5 * bp(N(0.5), 1500, 7000) * env(0.5, 0.004, 0.05), 1.2, 0.25), "lone_wave": lambda: air(200, 3800, 2.6, [(0, 0), (0.4, 1), (0.6, 0.6), (1, 0)]) * 0.8, "fog_swallow": lambda: room(air(120, 900, 3.4, [(0, 0), (0.5, 1), (1, 0)]) + 0.2 * wob(220, 3.4, 0.01, 0.5) * np.sin(np.pi * T(3.4) / 3.4), 5, 1.2),
})
BPM, BEAT = 75, 0.8
def music(c, n):
    fps, sc = c["fps"], c["score"]; s = np.arange(n) / SR; F = lambda f: f / fps; D, H, P, Z = F(c["drop"]), F(sc["hush"]), F(sc["pulse"]), F(sc["dread"]); E = D + sc["bars"] * 4 * BEAT; dry, wet = np.zeros((2, n)), np.zeros((2, n))
    def add(b, x, t, g=1.0, pan=0.0):
        i = int(round(t * SR)); x = np.atleast_2d(x)
        if i >= n or i < 0: return
        k = min(x.shape[1], n - i); b[0, i: i + k] += x[0, :k] * g * (1 - max(0, pan)); b[1, i: i + k] += x[-1, :k] * g * (1 + min(0, pan))
    curve = lambda *p: np.interp(s, *zip(*p)); sh = 2 ** (sc.get('shift', 0) / 12); hz = lambda m: 440 * sh * 2 ** ((m - 69) / 12)
    # 1. cold ground: sub + bowed metal, slowly breathing
    g = curve((0, 0.8), (P, 0.62), (Z, 0.85), (H - 0.03, 1.0), (H, 0), (E, 0), (E + 1.5, 0.75), (s[-1] - 1.2, 0.6), (s[-1], 0)); low = sum(np.sin(2 * np.pi * f * sh * s + i) * (0.7 + 0.3 * np.sin(2 * np.pi * r * s + i)) for i, (f, r) in enumerate(((36.71, .05), (55, .07), (73.42, .06), (73.8, .043)))); grit = bp(np.tanh(1.6 * low), 180, 900); add(dry, 0.32 * low * g + 0.5 * grit * g, 0)
    for i, (m, r) in enumerate(((50, .031), (57, .043), (62, .037), (64, .029), (69, .047))): x = sum(saw(hz(m), n / SR + 0.01, d)[:n] for d in (-3, 0, 4)); add(wet, lp(x, 520 + 60 * i) * g * (0.5 + 0.5 * np.sin(2 * np.pi * r * s + i * 1.7)) * 0.055, 0, 1, (-0.6, 0.6, -0.3, 0.4, 0)[i])
    # 2. the pulse: two soft low knocks a bar, then four, closer and closer; laid on the beat of the drop
    t = D - BEAT * np.ceil((D - P) / BEAT)
    while t < H - 0.1:
        a = (t - P) / (H - P); full = round((D - t) / BEAT)
        if a > 0.5 or full % 2 == 0: x = np.tanh((1.6 + 2.5 * a) * sweep(74, 36.7, 0.55) * env(0.55, 0.006, 0.13)); add(dry, x, t, 0.5 + 0.5 * a); add(wet, bp(x, 90, 900) + 0.5 * lp(crack(0.55, 0.02), 1200), t, 0.12 + 0.35 * a)
        for h in (0, 0.5): add(dry, lp(saw(hz(38), 0.32) + saw(hz(38), 0.32, 6), 240 + 1500 * a ** 2) * env(0.32, 0.01, 0.09), t + h * BEAT, 0.1 + 0.26 * a, -0.2 if h else 0.2)
        t += BEAT
    # 3. dread: strings that rub (D, E flat, A flat), sliding up a semitone while they come closer; the riser ends in nothing
    d = H - Z; x = T(d)[: int(d * SR)]; u = x / d
    for i, m in enumerate((62, 63, 68, 74, 75, 81)):
        f = hz(m) * 2 ** ((u ** 3) * (1 + 0.25 * i) / 12) * (1 + 0.0035 * np.sin(2 * np.pi * (4.6 + 0.3 * i) * x)); y = 2 * ((np.cumsum(f) / SR + i * 0.17) % 1) - 1; y = (lp(y, 900) * (1 - u) + lp(y, 3600) * u) * (0.7 + 0.3 * np.sin(2 * np.pi * (8 + 5 * u) * x + i)); add(wet, y * u ** 1.9, Z, 0.17 - 0.012 * i, (-1) ** i * 0.5)
    y = np.zeros(len(x))
    for o in range(5): pos = (o + u * 1.6) % 5; y += np.sin(2 * np.pi * np.cumsum(70 * 2 ** pos) / SR) * np.exp(-((pos - 2.5) ** 2) / 1.6)
    add(wet, (0.5 * y + 0.8 * bp(N(d)[: len(x)], 900, 8000)) * u ** 3.2, Z, 0.42)
    for b in (dry, wet): b[:, int(H * SR):] *= 0  # NOTHING
    pre = room(wet, 2.6, 0.9)[:, :n]; e = int(0.25 * SR); k = int(H * SR); pre[:, k: k + e] *= np.linspace(1, 0, e) ** 2; pre[:, k + e:] = 0; out = dry + pre; dry, wet, drums = np.zeros((2, n)), np.zeros((2, n)), np.zeros((2, n))
    # 4. THE DROP: half-time drums, 808 that glides, brass wall, low strings running
    kick = lambda: np.tanh(2.6 * (sweep(190, 44, 0.5) * env(0.5, 0.001, 0.13))) + 0.35 * hp(crack(0.5, 0.003), 1500)
    snare = lambda: 0.75 * sweep(260, 170, 0.45) * env(0.45, 0.001, 0.05) + 0.95 * bp(N(0.45), 900, 9500) * env(0.45, 0.001, 0.09) + 0.5 * np.roll(bp(N(0.45), 1200, 5000) * env(0.45, 0.002, 0.03), int(0.012 * SR)); side = np.ones(n); roots = sc.get('roots', (26, 26, 22, 24)); chords = sc.get('chords', ((50, 57, 62, 65), (50, 57, 62, 69), (46, 53, 62, 65), (48, 55, 64, 67)))
    def b808(m, m2, d): f = np.interp(T(d), [0, 0.04, d * 0.7, d], [hz(m) * 1.5, hz(m), hz(m), hz(m2)]); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.interp(T(d), [0, 0.004, d - 0.06, d], [0, 1, 0.55, 0]); return 0.75 * np.tanh(2.4 * y) + 0.5 * bp(np.tanh(7 * y), 160, 1600)
    for b in range(sc["bars"]):
        t0 = D + b * 4 * BEAT; r = roots[b % 4] + (12 if roots[b % 4] < 24 else 0); last = b == sc["bars"] - 1
        for q in (0, 1.75, 2.5) if b % 2 == 0 else (0, 0.75, 2.75, 3.25): add(drums, kick(), t0 + q * BEAT, 1.0 if q == 0 else 0.7); i = int((t0 + q * BEAT) * SR); w = int(0.24 * SR); side[i: i + w] = np.minimum(side[i: i + w], np.linspace(0.25, 1, w)[: len(side[i: i + w])])
        add(drums, snare(), t0 + 2 * BEAT, 0.9); add(wet, snare(), t0 + 2 * BEAT, 0.5)
        for h in range(16):
            if h % 2 == 0 or (b % 2 and h > 11): add(drums, hp(crack(0.07, 0.012 if h % 4 else 0.03), 7000), t0 + h * BEAT / 4, 0.16 + 0.1 * (h % 4 == 0), 0.35 if h % 4 else -0.35)
        add(dry, b808(r, r, 1.36), t0, 0.95); add(dry, b808(r + 12 if b % 2 else r, r, 0.56), t0 + 1.75 * BEAT, 0.7); add(dry, b808(r, r - 5 if last else r + 2, 1.15), t0 + 2.5 * BEAT, 0.85)
        dd = 4 * BEAT; op = np.interp(T(dd), [0, 0.09, 1.4, dd], [0, 1, 0.6, 0.25])
        for i, m in enumerate(chords[b % 4]): y = sum(saw(hz(m - 12), dd, k) for k in (-7, -2, 3, 8)); add(wet, np.tanh(0.6 * (lp(y, 420) + lp(y, 2300) * op ** 2)) * op, t0, 0.2, (-0.5, 0.2, 0.5, -0.2)[i])
        ch = chords[b % 4]; run = (ch[0], ch[2], ch[3], ch[2], ch[1], ch[2], ch[3], ch[3] + 1 if b % 2 else ch[2])
        for h in range(16): m = run[h % 8]; add(wet, (lp(saw(hz(m), 0.24) + saw(hz(m), 0.24, 5), 1500 + 700 * (h % 4 == 0))) * env(0.24, 0.008, 0.06), t0 + h * BEAT / 4, 0.17 if h % 4 == 0 else 0.11, 0.4 if h % 2 else -0.4)
    top = room(wet, 2.4, 0.55)[:, :n]; out += (dry + top) * side + drums; tail = np.where(s > E, np.exp(-(s - E) / 0.7), 1.0) * (s >= D); out = np.where(s >= D, out * tail, out)
    # 5. after: the ground comes back, and a lonely felt piano that never resolves
    out[0] += (0.26 * low + 0.45 * grit) * np.where(s > E, g, 0); out[1] += (0.26 * low + 0.45 * grit) * np.where(s > E, g, 0); w2 = np.zeros((2, n))
    def felt(m, d=3.2): f = hz(m); return lp(sum(np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * T(d)) * np.exp(-T(d) * (0.9 + 0.7 * k)) / k ** 1.5 for k in range(1, 8)) * np.minimum(1, T(d) / 0.006) + 0.05 * lp(N(d), 500) * env(d, 0.004, 0.03), 2600)
    line = sc.get('line', (74, 69, 65, 64, 62, 65, 70, 69, 74, 77, 76, 69)); i = 0; t = E + 2 * BEAT
    while t < s[-1] - 2.2: add(w2, felt(line[i % len(line)]), t, 0.5, (-0.3, 0.3)[i % 2]); (add(w2, felt(line[i % len(line)] - 24), t, 0.42) if i % 4 == 0 else None); t += BEAT * (2 if i % 4 != 3 else 3); i += 1
    return out + room(w2, 3.6, 1.1)[:, :n], (H, D, E)

def main(voice, cues, out):
    c = json.load(open(cues)); fps = c["fps"]; n = int(c["frames"] / fps * SR); v, _ = read_audio(voice); v = stereo(v); v = np.pad(v, ((0, 0), (0, max(0, n - v.shape[1]))))[:, :n]; ref = integrated(v); fx = np.zeros_like(v); names = [q[1] for q in c["sounds"]]
    for f, name, db, *p in c["sounds"]:
        if name not in FX: raise SystemExit(f"unknown sound '{name}'; choose from: {', '.join(FX)}")
        x = np.atleast_2d(FX[name]()); x = x if len(x) == 2 else stereo(x[0]); k = int(0.03 * SR); x = x * 1.0; x[:, -k:] *= np.linspace(1, 0, k); x = np.pad(x, ((0, 0), (0, max(0, int(0.45 * SR) - x.shape[1])))); x = normalize(x, ref + db, "momentary"); pan = p[0] if p else 0; x[0] *= 1 - max(0, pan) * 0.7; x[1] *= 1 + min(0, pan) * 0.7; place(fx, x, f / fps)
    mus, (H, D, E) = music(c, n); lv = c["score"].get("level", -10); s = np.arange(n) / SR; mus = mus / np.abs(mus).max(); iH, iD, iE = [int(q * SR) for q in (H, D, E)]
    parts = [(0, iH, lv), (iD, iE, lv + 14), (iE, n, lv - 1)]; gain = np.zeros(n)
    for a, b, l in parts: gain[a:b] = 10 ** ((ref + l - integrated(mus[:, a:b])) / 20)
    ge = int(0.6 * SR); gain[iE - 1: iE + ge] = np.linspace(gain[iE - 2], gain[min(n - 1, iE + ge)], ge + 1); mus = mus * gain
    ev = np.sqrt(np.maximum(0, signal.sosfiltfilt(signal.butter(2, 3, "lowpass", fs=SR, output="sos"), v.mean(0) ** 2))); talk = np.clip(ev / (np.percentile(ev[ev > ev.max() * 0.05], 60)), 0, 1); hot = (s >= D) & (s < E); duck = 1 - talk * np.where(hot, 0.7, 0.42); bed = mus * duck + fx * (1 - talk * 0.3); vo = v * np.where(hot, 1.4, 1.0); mix = vo + bed; e = int(0.6 * SR); mix[:, -e:] *= np.linspace(1, 0, e)
    for _ in range(4): mix = soft_limit(normalize(mix, -14), -2.0)
    write_wav(out, mix); ok = True
    def say(name, good, msg):
        nonlocal ok; ok &= bool(good); print(f"{name}: {msg} -> {'PASS' if good else 'FAIL'}")
    I, P = integrated(mix), true_peak(mix); say("SOUND", abs(I + 14) < 1 and P <= -1, f"{n / SR:.2f} s, {I:.1f} LUFS (goal -14), true peak {P:.1f} dBTP (at most -1)"); say("OWN SOUND", len(set(names)) == len(names) and len(names) >= 20, f"{len(names)} effects, {len(set(names))} different (every effect once, at least 20)")
    L = lambda x: 10 * np.log10(np.array([np.mean(x[:, i: i + SR // 5] ** 2) for i in range(0, n - SR // 5, SR // 20)]) + 1e-10); a, b = L(vo), L(bed); q = np.arange(len(a)) / 20; sp = a > np.percentile(a, 45); hotq = (q >= D) & (q < E)
    gc, gh = float(np.median((a - b)[sp & ~hotq])), float(np.median((a - b)[sp & hotq])); say("VOICE ON TOP", gc >= 7 and gh >= 2, f"{gc:.1f} dB in the calm parts (at least 7), {gh:.1f} dB in the drop (at least 2)")
    m = L(mix); hush = float(np.median(m[(q > H + 0.5) & (q < D - 0.25)])); build = float(np.percentile(m[(q > H - 6) & (q < H)], 60)); bang = float(np.percentile(m[(q >= D) & (q < D + 2.5)], 60)); rest = float(np.percentile(m[~((q > D - 0.2) & (q < E))], 95)); say("HUSH", 1.0 <= D - H <= 2.6 and hush <= build - 12, f"{D - H:.1f} s nothing before the drop (1-2.6), {build - hush:.0f} dB below the build (at least 12)"); say("DROP", bang >= hush + 18 and bang >= build + 3, f"{bang - hush:.0f} dB louder than the hush (at least 18), {bang - build:.1f} dB louder than the build (at least 3); loudest moment outside it {rest - bang:+.1f} dB")
    hs = signal.butter(3, 250, "highpass", fs=SR, output="sos")
    for nm, i, k in (("build", 0, iH), ("drop", iD, iE)): y = bed[:, i:k]; ph = integrated(signal.sosfilt(hs, y)) - integrated(y); say("PHONE " + nm, ph >= -9, f"above 250 Hz {ph:.1f} LU against all of it (at least -9)")
    print("RESULT:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
if __name__ == "__main__": main(*sys.argv[1:4])
