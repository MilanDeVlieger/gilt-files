// The planner: which clip goes out when. Used by the dashboard (preview) and by the workflow (the real thing), so both always agree.
export const DEFAULTS = { settings: { match: "gilt", review: 24, /* Shorts a day that Buffer may post on YouTube; the owner posts the others by hand */ youtube: 1, slots: ["09:00", "12:30", "19:00"], tz: "Europe/Brussels", perNight: 3, paused: false, generate: true, wish: "", platforms: { youtube: true, instagram: true, tiktok: true } }, channels: {}, clips: [], runs: [] };
export const PLATFORMS = ["youtube", "instagram", "tiktok"];
export const fill = (s) => ({ ...structuredClone(DEFAULTS), ...(s ?? {}), settings: { ...structuredClone(DEFAULTS.settings), ...(s?.settings ?? {}), platforms: { ...DEFAULTS.settings.platforms, ...(s?.settings?.platforms ?? {}) } } });
const parts = (ms, tz) => Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(ms).map((p) => [p.type, p.value]));
export const dayOf = (ms, tz) => { const p = parts(ms, tz); return `${p.year}-${p.month}-${p.day}`; };
export const timeOf = (ms, tz) => { const p = parts(ms, tz); return `${p.hour}:${p.minute}`; };
/** wall-clock time in a time zone -> UTC milliseconds, also around the summer-time change */
export const zoned = (day, time, tz) => { const want = Date.parse(`${day}T${time}:00Z`); let t = want; for (let i = 0; i < 3; i++) t += want - Date.parse(`${dayOf(t, tz)}T${timeOf(t, tz)}:00Z`); return t; };
export const addDays = (day, n) => new Date(Date.parse(day + "T12:00:00Z") + n * 864e5).toISOString().slice(0, 10);
export const open = (c) => c.status === "queued" || c.status === "scheduled";
/** a post that has gone out, is going out, or whose moment has passed can no longer be moved */
export const LOCK = 5 * 60e3;
export const locked = (c, now) => Object.values(c.posts ?? {}).some((p) => p.status === "sent" || p.status === "sending" || (p.id && Date.parse(p.due) < now + LOCK));
/** a clip of the night crew waits `review` hours before it may go out, so the owner can watch it first; a time chosen by hand always wins */
export const ready = (c, S) => (c.source === "night" && c.made ? Date.parse(c.made) + (S.review ?? 24) * 3600e3 : 0);
/** {clipId: ISO time} for every open clip that fits within `days` */
export const plan = (state, now, days = 14) => { const { settings: S, clips } = fill(state), out = {}; if (S.paused) return out; const slots = [], d0 = dayOf(now, S.tz); for (let i = 0; i < days; i++) for (const s of [...new Set(S.slots)].sort()) { const t = zoned(addDays(d0, i), s, S.tz); if (t > now + LOCK) slots.push(t); }
  const taken = new Set(clips.flatMap((c) => (locked(c, now) ? Object.values(c.posts).map((p) => Date.parse(p.due)) : []))); const L = clips.filter((c) => open(c) && !locked(c, now));
  for (const c of L) if (c.pin && Date.parse(c.pin) > now + LOCK) { out[c.id] = new Date(c.pin).toISOString(); taken.add(Date.parse(c.pin)); }
  const free = slots.filter((t) => !taken.has(t)); for (const c of L) if (!out[c.id]) { const i = free.findIndex((t) => t >= ready(c, S)); if (i >= 0) out[c.id] = new Date(free.splice(i, 1)[0]).toISOString(); }
  // the best clip of a day opens that day (and is the one for YouTube); a clip the owner put somewhere by hand stays there
  const first = new Set(); for (let i = 0; i < days; i++) first.add(zoned(addDays(d0, i), [...S.slots].sort()[0], S.tz)); const byDay = {}; for (const c of L) if (out[c.id] && !c.pin) (byDay[dayOf(Date.parse(out[c.id]), S.tz)] ??= []).push(c);
  for (const D of Object.values(byDay)) { D.sort((a, b) => out[a.id].localeCompare(out[b.id])); const t = D.map((c) => out[c.id]), t0 = Date.parse(t[0]); if (!first.has(t0) || D.some((c) => c.moved)) continue; const best = D.filter((c) => ready(c, S) <= t0).reduce((a, c) => (!a || (c.score ?? 0) > (a.score ?? 0) ? c : a), null); if (best) [best, ...D.filter((c) => c !== best)].forEach((c, i) => { out[c.id] = t[i]; }); }
  return out; };
const lives = (q) => q?.id && q.status !== "error";
/** ids of the clips that Buffer posts on YouTube: the first `settings.youtube` of every day */
export const forYouTube = (state, now, P = plan(state, now)) => { const s = fill(state), S = s.settings, used = {}, out = new Set(), take = (id, t) => { const d = dayOf(Date.parse(t), S.tz); if ((used[d] ?? 0) < S.youtube) { used[d] = (used[d] ?? 0) + 1; out.add(id); } }; for (const c of s.clips) if (locked(c, now) && lives(c.posts?.youtube)) take(c.id, c.posts.youtube.due);
  for (const [id, t] of Object.entries(P).sort((a, b) => a[1].localeCompare(b[1]))) if (!s.clips.find((c) => c.id === id)?.yt) take(id, t); return out; };
/** clips of today and the last ten days that the owner still has to post on YouTube: [{c, due}], oldest first */
export const byHand = (state, now, P = plan(state, now)) => { const s = fill(state), S = s.settings; if (!S.platforms.youtube || !s.channels.youtube) return []; const Y = forYouTube(s, now, P), today = dayOf(now, S.tz); return s.clips.map((c) => ({ c, due: locked(c, now) ? Object.values(c.posts).map((q) => q.due).sort()[0] : P[c.id] })).filter(({ c, due }) => due && c.video && !c.yt && c.status !== "hidden" && !lives(c.posts?.youtube) && !Y.has(c.id) && dayOf(Date.parse(due), S.tz) <= today && Date.parse(due) > now - 10 * 864e5).sort((a, b) => a.due.localeCompare(b.due)); };
/** how many clips the night crew has to make so that tomorrow is full: always one day ahead */
export const needed = (state, now) => { const s = fill(state), S = s.settings; if (!S.generate || S.paused) return 0; const next = addDays(dayOf(now, S.tz), 1), P = plan(s, now, 3); return Math.max(0, S.perNight - Object.values(P).filter((t) => dayOf(Date.parse(t), S.tz) === next).length); };
