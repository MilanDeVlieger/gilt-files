// KIT · HOOK: the first second and a half. Every film opens with another MOVE; every film LANDS with the same gold strike and gets the same gold place stamp.
// opening("glitch") → { move, land, fx, sounds }. `land` = the frame on which the move ends and the object stands there: the gold strike sounds on it.
export type Fx = { /** torn strips 0-1 */ tear: number; /** red and blue apart */ split: number; /** blur towards the centre */ zoom: number; /** gold light over the picture */ flash: number; /** 0 = black */ lit: number; /** everything grey except gold */ mono: number; /** film running back */ rewind: number; /** shake in metres at 1 m */ shake: number };
export const CALM: Fx = { tear: 0, split: 0, zoom: 0, flash: 0, lit: 1, mono: 0, rewind: 0, shake: 0 };
export type Move = "glitch" | "appear" | "crash" | "match" | "fall" | "freeze" | "rewind";
export type Hook = { move: Move; land: number; fx: (f: number) => Partial<Fx>; sounds: [number, string, number, number?][] };
const fall = (f: number, a: number, n: number) => (f < a || f >= a + n ? 0 : (1 - (f - a) / n) ** 2), LAND: Record<Move, number> = { glitch: 13, appear: 22, crash: 12, match: 36, fall: 10, freeze: 24, rewind: 36 };
/** land: only for match and rewind (24-54): the frame of the last quick cut */
export const opening = (move: Move, o: { land?: number } = {}): Hook => { const L = o.land ?? LAND[move]; if (L < 6 || L > 54) throw new Error("opening: land must be between frame 6 and 54");
  const own: Record<Move, (f: number) => Partial<Fx>> = {
    glitch: (f) => ({ tear: Math.max(f < 5 ? 1 : 0, fall(f, 7, 4), f >= L - 1 && f < L + 3 ? 0.8 : 0, f >= L + 9 && f < L + 11 ? 0.35 : 0), split: Math.max(fall(f, 0, 9), fall(f, L - 1, 12)) }),
    appear: (f) => ({ lit: f < 5 ? 1 : f < 10 ? 0.04 : f < 14 ? 1 : f < L ? 0.03 : 1, split: fall(f, L, 8) * 0.6 }),
    crash: (f) => ({ zoom: f < L ? Math.sin((Math.PI * (f + 2)) / (L + 3)) : 0, split: fall(f, L - 2, 9) * 0.7, shake: fall(f, L, 9) * 0.02 }),
    match: (f) => ({ zoom: fall(f, L, 6) * 0.35, split: fall(f, L, 7) * 0.5 }),
    fall: (f) => ({ shake: fall(f, L, 13) * 0.045, split: fall(f, L, 7) * 0.7 }),
    freeze: (f) => ({ mono: f < L ? 0 : f < L + 46 ? 1 : 1 - Math.min(1, (f - L - 46) / 14), split: fall(f, L, 6) * 0.5 }),
    rewind: (f) => ({ rewind: f >= L - 15 && f < L ? 1 : 0, tear: f >= L - 15 && f < L ? 0.28 : fall(f, L, 4) * 0.7, split: Math.max(f >= L - 15 && f < L ? 0.5 : 0, fall(f, L, 8)) }) };
  return { move, land: L, fx: (f) => ({ ...(f > L + 70 ? {} : own[move](f)), flash: fall(f, L, 7) * 0.55 }), sounds: [[0, `hook_${move}`, move === "glitch" ? -7 : -3], [L, "gilt_strike", 0]] }; };
/** which picture of a row is on: beat(f, [0, 7, 13]) = 0, 1, 2. For things that swap in a glitch or stand closer after every flicker */
export const turn = (f: number, at: number[]) => { let i = 0; while (i < at.length - 1 && f >= at[i + 1]) i++; return i; };
/** height of a thing that falls from `h` metres and hits at frame `land`, with one small bounce */
export const drop = (f: number, h: number, land = LAND.fall) => { const t = f / land; if (t < 1) return h * (1 - t * t); const b = (f - land) / 7; return b < 1 ? h * 0.05 * 4 * b * (1 - b) : 0; };
/** story time that stands still from frame `land` on, but for a breath: frozen(f, 24, 1.2) */
export const frozen = (f: number, land = LAND.freeze, speed = 1) => (Math.min(f, land) / 30) * speed + Math.max(0, f - land) * 0.0004;
/** the stamp: the first place of the film arrives in gold, torn and pulled straight again. Same in every film */
export const STAMP = { frames: 58, sound: "gilt_stamp", db: -4 };
