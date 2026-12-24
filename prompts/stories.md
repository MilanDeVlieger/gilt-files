Today is {{DATE}}. Choose and write {{COUNT}} new film(s) for Gilt Files: true heists and escapes.

{{ORDER}}1. Think of twelve candidates without searching: bank and jewel robberies, art thefts, train and airport robberies, prison and camp escapes, escapes over borders, clever cons, all over the world and through all centuries. Throw out: anything younger than ten years, minors as victims, a case still in court, stories that are only famous for deaths, attacks or cruelty, stories without a sourced tense moment.
2. Score the rest 0-2 on: two independent readable sources · one strange OBJECT that fills the first frame · a person who wants something in four words · a wall that seems impossible and a small tool that beats it · a turn through a detail or a mistake · ONE second in which everything is decided and that can be SHOWN with things (a door, a lock, a light, a head that falls). That second is the drop. Keep the {{COUNT}} best, clearly different from each other and from what was made before. It must be buildable: at most four places, at least two of them close to the finished places in the guide (cell block, service shaft, night sea with a raft, roof, table with papers, vault, office corridor, wall of deposit boxes, woods, night street, museum room, dug tunnel) and at most two you build yourself; no crowds, no animals, no fire or explosions as the main thing.
3. Look it up: at most {{SEARCHES}} searches or pages in all. Every claim names the sources that literally say it. Sources disagree = the careful form. Unknown stays unknown.
4. Write six hooks of at least three types, choose one. Write the last and the first line together. Then the script. Then read it as someone who knows nothing: is there one moment where he does not know where he is, who is meant, or why this matters? Repair it. Delete a tenth.

{{WISH}}Already made (choose other events, objects, places and drops):
{{HISTORY}}

What did best so far (learn from the pattern, do not copy):
{{BEST}}

5. Give every film an honest score from 1 to 100: how likely is a stranger to stop, stay to the end and watch again? Up to 30 for the hook (one strange object, you need the answer), 25 for the drop (does it hit without explanation?), 20 for how many people know or care about the place or the thing, 15 for how clear it is after one hearing, 10 for the last line. The best of the night opens the day and goes to YouTube, so never the same number twice.

Script format: `# HOOK |` first, then a chapter per place or time: `# where | when` (at most 26 characters each; also the label on screen), at least four of these besides the hook. After every sentence a silence in seconds: `[0.25]` between two steps of one thought, `[0.4]` normal, `[0.85]` at the end of a chapter or after something frightening. At least five silences of 0.8 or more; together no more than 24 s. Exactly one `[!1.9]`: the held breath right before the drop, after the sentence that lets it happen. The two or three short lines right after the drop end with `[~]` (the next line waits for the beat). 135-170 words, of which 85-105 before `[!1.9]`: the drop falls at 50-66 % of the film. Numbers as people say them. A chapter is at most 350 characters. No quotes, no dashes in the middle of sentences, no abbreviations that sound odd when read aloud.
The norm, for its form only (never this story again):
{{EXAMPLE_SCRIPT}}

And its story file, for the form:
{{EXAMPLE_STORY}}

Write {{OUT}} as JSON, nothing else:
{"films": [{"id": "three-to-five-words-with-dashes", {{ORDERED}}"score": 74, "title": "4-9 words, true, makes curious, no spoiler", "caption": "1-2 sober sentences for under the video, without the ending", "hashtags": ["#shorts", "#truecrime or #history", "4-6 more"], "comment": "a question to pin that people want to answer", "topic": {"nl": "the subject in Dutch, max 12 words", "url": "your best source"}, "hero": "the hero objects and how they look, for the director", "places": "which places, which person is where", "story": {…exactly the fields of the example story file…}, "script": ["# HOOK |", "…one line per item…"]}]}
