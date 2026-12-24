Direct the film "{{TITLE}}" ({{ID}}). The narrator is recorded: {{SECONDS}} s, {{FRAMES}} frames, the drop at frame {{DROP}} ({{PERCENT}} %).

Script with the frame on which each sentence and each part of a sentence starts:
{{SCRIPT}}

The opening, the most important two seconds of the film: move `{{MOVE}}`. {{OPENING}}
What matters: {{WHY}}
Hero objects: {{HERO}}
Places: {{PLACES}}
What the pictures may invent, and nothing more: {{RECON}}
Tune: TUNES.{{TUNE}}

Work like this:
1. Read `studio/examples/places/scene.ts` (one good shot in every finished place). Look at two or three shots of `studio/examples/alcatraz/scene.ts` when you want an example of acting, falling things or the drop. Do not read the kit files, the guide has what you need; only grep one when a call fails.
2. Write `studio/films/{{ID}}/cast.ts`, `scene.ts` and `sounds.ts` in one go: first a list for yourself of sentence → what we SEE (thing, size, angle, light), with no two neighbours alike.
3. Run `node pipeline/film.mjs check {{ID}}` until the numbers pass, then first Read `out/hook-{{ID}}.jpg`, the opening frame by frame: would it stop a thumb without sound? is the first frame strange, large and lit? does every quick frame show something else? is the object sharp where the move lands? does the gold stamp stand clear of the subject? Then Read `out/sheet-{{ID}}.jpg` and judge every shot as a strict cinematographer: do I see within half a second what the voice says? is the subject lit, sharp and inside the frame, above the captions? do hands touch what they hold? is anything floating, cut through or burnt out? is the hook strange and strong, and the drop the best picture of the film?
4. Repair everything that is wrong in one go, check again. Use `node pipeline/film.mjs look {{ID}} 12,340,350` (at most 8 frames, larger) for the hook, the hero objects, the hush and the drop. Usually two or three rounds are enough; stop when no shot is weak and the last check says PASS.
