// KIT · MOTION: poses as pure functions of the frame. Feet are PLANTED: gait() runs on distance travelled, so any speed curve works without sliding.
import type { Foot, Pose, V3 } from "./figure";
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
export const ramp = (f: number, a: number, b: number) => smooth((f - a) / (b - a || 1));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const mix3 = (a: V3, b: V3, t: number): V3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
/** 0 → 1 → 0 bump: rises over `up` frames from f0, holds, falls */
export const pulse = (f: number, f0: number, up: number, hold: number, down: number) => ramp(f, f0, f0 + up) * (1 - ramp(f, f0 + up + hold, f0 + up + hold + down));
/** strike with overshoot: quick arrival, small bounce back */
export const snap = (f: number, f0: number, n = 7) => { const t = (f - f0) / n; if (t <= 0) return 0; return 1 - Math.exp(-4.2 * t) * Math.cos(5.2 * t); };
export const noise = (t: number, s = 0) => (Math.sin(t * 1.3 + s * 7.1) + Math.sin(t * 2.17 + s * 3.7) * 0.6 + Math.sin(t * 3.71 + s * 1.9) * 0.3) / 1.9;

export type Path = { len: number; at: (s: number) => { x: number; y: number; z: number; yaw: number } };
/** polyline path with rounded corners; points are [x, y, z] on the ground (stairs and ramps allowed) */
export const path = (pts: V3[], round = 0.8): Path => {
  const P: V3[] = [pts[0]]; for (let i = 1; i < pts.length - 1; i++) { const a = pts[i - 1], b = pts[i], c = pts[i + 1], la = Math.hypot(b[0] - a[0], b[2] - a[2]), lc = Math.hypot(c[0] - b[0], c[2] - b[2]), r = Math.min(round, la / 2, lc / 2), p = mix3(b, a, r / la), q = mix3(b, c, r / lc); for (let k = 0; k <= 8; k++) { const t = k / 8; P.push(mix3(mix3(p, b, t), mix3(b, q, t), t)); } } P.push(pts[pts.length - 1]);
  const S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][2] - P[i - 1][2])); const len = S[S.length - 1];
  const raw = (s: number): V3 => { const q = clamp(s, 0, len); let i = 1; while (i < S.length - 1 && S[i] < q) i++; return mix3(P[i - 1], P[i], (q - S[i - 1]) / (S[i] - S[i - 1] || 1)); };
  return { len, at: (s) => { const p = raw(s), a = raw(Math.max(0, Math.min(len - 0.3, s - 0.15))), b = raw(Math.min(len, Math.max(0.3, s + 0.15))); return { x: p[0], y: p[1], z: p[2], yaw: Math.atan2(b[0] - a[0], b[2] - a[2]) }; } };
};

/** walk or run along a path. s = metres travelled (your speed curve), run 0 = walk … 1 = sprint.
 *  Returns a full Pose; override hands, head or lean afterwards. Stairs: pass `step` (tread length) and the feet land on the path height. */
export function gait(p: Path, s: number, run = 0, o: { bag?: boolean; seed?: number } = {}): Pose {
  const base = mix(0.7, 1.28, run), n = Math.max(1, Math.round(p.len / base)), L = p.len / n, duty = mix(0.62, 0.36, run), c = p.at(s), feet: Foot[] = [];
  const phase = (i: number) => s / (2 * L) + 0.06 + (i ? 0.5 : 0), W = mix(0.085, 0.05, run);
  for (const i of [0, 1]) { const ph = phase(i), k = Math.floor(ph), fr = ph - k, plant = (kk: number) => clamp((kk - (i ? 0.5 : 0) - 0.06 + duty / 2) * 2 * L, 0, p.len), w = i ? 0 : Math.PI; void w; const sx = i ? -1 : 1;
    const put = (d: number) => { const q = p.at(d); return { p: [q.x + Math.cos(q.yaw) * sx * W, q.y, q.z - Math.sin(q.yaw) * sx * W] as V3, yaw: q.yaw }; };
    if (fr < duty) { const q = put(plant(k)), t = fr / duty, end = ramp(t, 0.62, 1), live = clamp((p.len - s) / 0.4) * clamp(s / 0.2); feet.push({ ...q, pitch: (-0.32 * (1 - ramp(t, 0, 0.18)) * (1 - run) + 0.75 * end) * live }); }
    else { const t = (fr - duty) / (1 - duty), a = put(plant(k)), b = put(plant(k + 1)), e = smooth(t), q = mix3(a.p, b.p, e); q[1] = mix(a.p[1], b.p[1], smooth(clamp(t * 1.4))) + Math.sin(Math.PI * t) * mix(0.09, 0.34, run) * (t < 0.5 ? 1 : 0.75); const far = Math.hypot(b.p[0] - a.p[0], b.p[2] - a.p[2]) > 0.05 ? 1 : 0; if (!far) q[1] = b.p[1]; feet.push({ p: q, yaw: mix(a.yaw, a.yaw + wrap(b.yaw - a.yaw), e), pitch: far * mix(mix(0.75, 1.25, run) * (1 - ramp(t, 0.1, 0.7)), -0.3, ramp(t, 0.7, 1)) }); } }
  const w = phase(0) * Math.PI * 2, move = clamp((p.len - s) / 0.5) * clamp(s / 0.3), sw = Math.sin(w + 0.9), bob = Math.cos(2 * w + 0.4), fx = Math.sin(c.yaw), fz = Math.cos(c.yaw), hip = mix(0.915 + 0.014 * bob * move, 0.855 + 0.045 * bob, run);
  const hand = (i: number): V3 => { const q = (i ? -1 : 1) * -sw * move, sx = i ? -1 : 1, r = run, fwd = mix(0.05 + 0.2 * q, 0.16 + 0.27 * q, r), up = mix(0.83 + 0.045 * Math.abs(q) + 0.05 * q, 1.08 + 0.17 * q, r), out = mix(0.255, 0.235 - 0.07 * Math.max(0, q), r); return [c.x + fx * fwd + Math.cos(c.yaw) * sx * out, c.y + up, c.z + fz * fwd - Math.sin(c.yaw) * sx * out]; };
  return { pos: [c.x, c.y, c.z], yaw: c.yaw, hip, lean: mix(0.05, 0.27, run) * (0.4 + 0.6 * move), twist: -sw * mix(0.1, 0.24, run) * move, side: 0.02 * Math.cos(w), head: { pitch: mix(0, -0.14, run) }, footL: feet[0], footR: feet[1], handL: hand(0), handR: hand(1), curlL: mix(0.35, 0.8, run), curlR: mix(0.35, 0.8, run), elbowOut: mix(0.25, 0.05, run) };
}
export const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** a person standing at p, weight on one leg, breathing. local() turns body-space points into world targets for the hands */
export const local = (pos: V3, yaw: number, right: number, up: number, front: number): V3 => [pos[0] - Math.cos(yaw) * right + Math.sin(yaw) * front, pos[1] + up, pos[2] + Math.sin(yaw) * right + Math.cos(yaw) * front];
export function stand(pos: V3, yaw: number, f = 0, o: { seed?: number; hip?: number; wide?: number } = {}): Pose {
  const s = o.seed ?? 0, b = Math.sin(f / 17 + s), w = o.wide ?? 0.12, sway = noise(f / 40, s) * 0.012, q: V3 = [pos[0] + sway, pos[1], pos[2]];
  return { pos: q, yaw, hip: (o.hip ?? 0.915) + b * 0.003, lean: 0.03 + b * 0.012, twist: 0.05 * noise(f / 50, s + 2), head: { yaw: 0.12 * noise(f / 34, s + 4), pitch: 0.03 * b }, footL: { p: local(pos, yaw, -w, 0, 0.05), yaw: yaw + 0.22 }, footR: { p: local(pos, yaw, w, 0, -0.04), yaw: yaw - 0.28 } };
}
/** knee down / squat: hip height falls with k, body folds over the thighs, feet stay where they are */
export function crouch(pos: V3, yaw: number, k: number, f = 0, seed = 0): Pose { const p = stand(pos, yaw, f, { seed, wide: 0.15 }); p.hip = mix(0.915, 0.42, k); p.lean = mix(0.03, 0.55, k); p.footR = { p: local(pos, yaw, 0.15, 0, -0.04 - 0.22 * k), yaw: yaw - 0.15, pitch: 0.75 * k }; p.footL = { p: local(pos, yaw, -0.13, 0, 0.05 + 0.18 * k), yaw: yaw + 0.12 }; return p; }
const lf = (a: Foot, b: Foot, t: number): Foot => ({ p: mix3(a.p, b.p, t), yaw: mix(a.yaw ?? 0, (a.yaw ?? 0) + wrap((b.yaw ?? 0) - (a.yaw ?? 0)), t), pitch: mix(a.pitch ?? 0, b.pitch ?? 0, t) });
/** blend two poses (hands included when both have them). Use it for short changes: with far-apart feet it slides */
export function blend(a: Pose, b: Pose, t: number): Pose { if (t <= 0) return a; if (t >= 1) return b; const m = (k: "hip" | "lean" | "side" | "twist" | "bend" | "curlL" | "curlR" | "elbowOut", d = 0) => mix(a[k] ?? d, b[k] ?? d, t), h = (k: "handL" | "handR", r: number): V3 | undefined => { if (!a[k] && !b[k]) return undefined; const rest = (q: Pose) => q[k] ?? local(q.pos, q.yaw, r * 0.25, 0.8, 0.06); return mix3(rest(a), rest(b), t); };
  return { pos: mix3(a.pos, b.pos, t), yaw: a.yaw + wrap(b.yaw - a.yaw) * t, hip: m("hip", 0.93), lean: m("lean"), side: m("side"), twist: m("twist"), bend: m("bend"), curlL: m("curlL", 0.35), curlR: m("curlR", 0.35), elbowOut: m("elbowOut", 0.25), head: { yaw: mix(a.head?.yaw ?? 0, b.head?.yaw ?? 0, t), pitch: mix(a.head?.pitch ?? 0, b.head?.pitch ?? 0, t), roll: mix(a.head?.roll ?? 0, b.head?.roll ?? 0, t) }, footL: lf(a.footL, b.footL, t), footR: lf(a.footR, b.footR, t), handL: h("handL", -1), handR: h("handR", 1) }; }
/** travel curve: metres after f frames, accelerating over `ease` frames at both ends */
export const travel = (f: number, f0: number, f1: number, len: number, ease = 10) => { const T = f1 - f0, t = clamp(f - f0, 0, T), e = Math.min(ease, T / 2), V = len / (T - e); return t < e ? (V * t * t) / (2 * e) : t > T - e ? len - (V * (T - t) ** 2) / (2 * e) : V * (t - e / 2); };
