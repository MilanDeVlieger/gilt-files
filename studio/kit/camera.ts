// KIT · ONE CAMERA. The whole short is one path: one list of keys, one spline, no cuts and no teleports.
// Keys: { f, pos, look, fov?, roll? }. Between keys position and look move on a smooth monotone curve (no overshoot, so it cannot swing through a wall).
import type { V3 } from "./figure";
import { noise } from "./motion";
export type Key = { f: number; pos: V3; look: V3; fov?: number; roll?: number; focus?: number };
export type Cam = { pos: V3; target: V3; fov: number; roll: number; focus: number };
const curve = (x: number[], y: number[]) => { const n = x.length, d: number[] = [], m: number[] = []; for (let i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / (x[i + 1] - x[i])); m[0] = 0; m[n - 1] = 0;
  for (let i = 1; i < n - 1; i++) { if (d[i - 1] * d[i] <= 0) m[i] = 0; else { const h0 = x[i] - x[i - 1], h1 = x[i + 1] - x[i], a = 2 * h1 + h0, b = h1 + 2 * h0; m[i] = (a + b) / (a / d[i - 1] + b / d[i]); } }
  return (q: number) => { if (q <= x[0]) return y[0]; if (q >= x[n - 1]) return y[n - 1]; let i = 0; while (q > x[i + 1]) i++; const h = x[i + 1] - x[i], t = (q - x[i]) / h, t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * y[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * y[i + 1] + (t3 - t2) * h * m[i + 1]; }; };
export function oneTake(keys: Key[], o: { hand?: number; shakes?: { f: number; k: number; n?: number }[] } = {}) {
  for (let i = 1; i < keys.length; i++) if (keys[i].f <= keys[i - 1].f) throw new Error(`camera key ${i}: f ${keys[i].f} is not after f ${keys[i - 1].f}`);
  const x = keys.map((k) => k.f), ax = (g: (k: Key) => number) => curve(x, keys.map(g)), P = [0, 1, 2].map((i) => ax((k) => k.pos[i])), T = [0, 1, 2].map((i) => ax((k) => k.look[i])), V = ax((k) => k.fov ?? 52), R = ax((k) => k.roll ?? 0), dist = (k: Key) => Math.hypot(k.pos[0] - k.look[0], k.pos[1] - k.look[1], k.pos[2] - k.look[2]), Fo = ax((k) => k.focus ?? dist(k)), h = o.hand ?? 0.012;
  return (f: number): Cam => { const t = f / 24; let sx = 0, sy = 0; for (const s of o.shakes ?? []) { const d = f - s.f; if (d >= 0 && d < (s.n ?? 14)) { const a = s.k * (1 - d / (s.n ?? 14)) ** 2; sx += a * Math.sin(d * 2.3); sy += a * Math.cos(d * 1.9); } }
    const pos: V3 = [P[0](f) + noise(t, 1) * h, P[1](f) + noise(t, 2) * h, P[2](f) + noise(t, 3) * h], d = Math.max(0.3, Fo(f)); return { pos, target: [T[0](f) + noise(t * 0.8, 4) * h * d * 0.5 + sx, T[1](f) + noise(t * 0.8, 5) * h * d * 0.5 + sy, T[2](f) + noise(t * 0.8, 6) * h * d * 0.5], fov: V(f), roll: R(f) + noise(t * 0.6, 7) * 0.5, focus: Fo(f) }; };
}
