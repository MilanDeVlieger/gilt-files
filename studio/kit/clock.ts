// KIT · CLOCK: every time in a film comes from the spoken words.
type Word = { w: string; a: number; b: number }; const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
/** clock(words)("the guard reaches") = the frame on which that PHRASE starts. A phrase never hits the wrong "He". */
export const clock = (words: Word[]) => (phrase: string, lead = 0) => { const p = phrase.split(/\s+/).map(norm), n = words.map((q) => norm(q.w)); for (let i = 0; i + p.length <= n.length; i++) if (p.every((x, k) => n[i + k] === x)) return Math.max(0, Math.round(words[i].a * 30) - lead); throw new Error(`"${phrase}" is not spoken`); };
