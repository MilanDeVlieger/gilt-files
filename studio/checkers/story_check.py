"""The gate before anything is built: is this a TRUE story, is every claim sourced, does the script have the shape of a short?

    python checkers/story_check.py examples/antwerp

Reads story.json + script.txt (+ words.json if there). A FAIL means: do not build yet. This checks the paperwork, not the truth:
opening and reading the sources stays your job.
"""
import json, os, re, sys
d = sys.argv[1]; s = json.load(open(os.path.join(d, "story.json"), encoding="utf8")); txt = open(os.path.join(d, "script.txt"), encoding="utf8").read().strip(); chap = [q[1:].split("|") for q in txt.splitlines() if q.startswith("#")]; directed = "{" in txt or bool(chap); txt = "\n".join(q for q in txt.splitlines() if not q.startswith("#")); drops = re.findall(r"\[!([\d.]+)\]", txt); moods = re.findall(r"^\{(\w+)\}", txt, re.M); stops = [float(x) for x in re.findall(r"\[!?([\d.]+)\]", txt)]; txt = re.sub(r"\s*\[[!~\d.]+\]|\{\w+\}\s*", "", txt)
ok = True
def say(name, good, msg):
    global ok; ok &= bool(good); print(f"{name}: {msg} -> {'PASS' if good else 'FAIL'}")
say("TRUE", s.get("true_story") is True and all(s.get(k) for k in ("event", "place", "date")), f"{s.get('event')} / {s.get('place')} / {s.get('date')}")
src = s.get("sources", {}); say("SOURCES", len(src) >= 2 and all(v.get("url", "").startswith("http") for v in src.values()), f"{len(src)} sources with a link (at least 2, independent)")
cl = s.get("claims", []); ghost = [x for c in cl for x in c.get("sources", []) if x not in src]; one = [c for c in cl if len(set(c.get("sources", []))) == 1 and c.get("single")]; bad = [c["says"][:50] for c in cl if len(set(c.get("sources", []))) < 2 and c not in one]
say("CLAIMS", len(cl) >= 5 and not bad and not ghost, f"{len(cl)} claims, {len(bad)} without 2 sources or a reason {bad or ''} {ghost or ''}")
say("SINGLE", len(one) <= len(cl) / 3 and not (cl and cl[0] in one), f"{len(one)} details rest on one source (at most a third, never the hook): {[c['says'] for c in one]}")
norm = lambda x: re.sub(r"[^a-z0-9 ]", "", x.lower().replace("-", " ")).split(); cov = set(w for c in s.get("claims", []) for w in norm(c["says"]))
sent = [x.strip() for x in re.split(r"(?<=[.?!])\s+", re.sub(r"\s+", " ", txt)) if x.strip()]; loose = [x for x in sent if re.search(r"\d|hundred|thousand|million|billion|first|biggest|only|never|always", x, re.I) and len(set(norm(x)) & cov) < min(3, len(norm(x)))]
say("NUMBERS", not loose, f"sentences with a number or superlative that no claim covers: {loose or 'none'}")
say("ARC", all(s.get(k) for k in ("person", "want", "obstacle", "turn", "price", "plant", "payoff")), "person, want, obstacle, turn, price, plant, payoff filled in")
say("RECONSTRUCTION", len(s.get("reconstruction", [])) >= 1, "what the pictures invent is written down")
h = s.get("hooks_tried", []); say("HOOKS", len(h) >= 6 and len({x["type"] for x in h}) >= 3 and sum(bool(x.get("chosen")) for x in h) == 1, f"{len(h)} hooks of {len({x['type'] for x in h})} types, one chosen (at least 6 of 3)")
n = len(txt.split()); say("LENGTH", 60 <= n <= 185, f"{n} words (60-185)")
say("HOOK LINE", len(sent[0].split()) <= 12, f"{len(sent[0].split())} words (at most 12): {sent[0]}")
avg = n / len(sent); long = [x for x in sent if len(x.split()) > 20]; say("SENTENCES", avg <= 11 and not long, f"average {avg:.1f} words (at most 11), longest {max(len(x.split()) for x in sent)} (at most 20)")
turns = [i for i, x in enumerate(sent) if re.match(r"(But|Except|So|Then|Until|Now|Only|One day|Maar|Tot|Dus|Behalve)\b", x)]; pos = [len(" ".join(sent[:i]).split()) / n for i in turns]; gap = max([b - a for a, b in zip([0] + pos, pos + [1])]) if pos else 1
say("TURNS", len(turns) >= 3 and gap <= 0.5, f"{len(turns)} but/so/except turns, longest stretch without one {gap * 100:.0f} % of the script (at most 50)")
sp = s.get("suspense", {}); say("SUSPENSE", all(sp.get(k) for k in ("viewer_knows", "clock", "near_miss", "calm_before")) and (directed or 1 <= len(stops) <= 6 and sum(stops) <= 5), f"viewer_knows, clock, near_miss, calm_before filled in; {len(stops)} held breaths, {sum(stops):.1f} s in all")
if directed:
    dr = s.get("drop", {}); say("ONE DROP", len(drops) == 1 and 1.2 <= float(drops[0]) <= 2.6 and all(dr.get(k) for k in ("moment", "word_before", "why_it_hits")), f"{len(drops)} [!] in the script (exactly 1, 1.2-2.6 s held breath): {dr.get('moment')}")
    if chap:  # the monologue format: does a stranger always know where he is, and does he get time to think?
        lab = [c for c in chap if c[0].strip() != "HOOK"]; say("WHERE ARE WE", len(lab) >= 4 and all(len(c) == 2 and c[0].strip() and c[1].strip() for c in lab), f"{len(lab)} chapters with a place and a time (at least 4)")
        lg = [x for x in sent if len(x.split()) > 14]; glue = re.findall(r"\band then\b", txt, re.I); say("ONE STEP PER SENTENCE", not lg and not glue, f"longer than 14 words: {lg or 'none'}; 'and then': {len(glue)}")
        say("ROOM TO BREATHE", len([x for x in stops if x >= 0.8]) >= 5 and len(stops) >= 0.75 * len(sent), f"{len(stops)} written silences on {len(sent)} sentences, {len([x for x in stops if x >= 0.8])} long ones of 0.8 s or more (at least 5)")
    else: say("DIRECTION", len(set(moods)) >= 4 and all(a != b or b != c or c != e for a, b, c, e in zip(moods, moods[1:], moods[2:], moods[3:])), f"{len(moods)} directed lines, {len(set(moods))} moods (at least 4, never 4 the same in a row)")
wp = os.path.join(d, "words.json")
if os.path.exists(wp):
    w = json.load(open(wp, encoding="utf8")); T = w[-1]["b"]; tp = os.path.join(d, "timing.json"); D = json.load(open(tp))["drop"] / 30 if os.path.exists(tp) else -1; q = max((b["a"] - a["b"], a["w"]) for a, b in zip(w, w[1:]) if not a["b"] <= D <= b["a"])
    say("VOICE", len(w) == n and T <= (85 if directed else 75) and w[0]["a"] <= 0.35 and q[0] <= 1.8, f"{len(w)}/{n} words timed, {T:.1f} s, first word at {w[0]['a']:.2f} s, {n / T * 60:.0f} words per minute, longest silence {q[0]:.2f} s after '{q[1]}'")
print("RESULT:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
