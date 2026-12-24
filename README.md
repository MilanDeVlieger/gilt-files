# Gilt Files

Maakt elke nacht drie misdaadfilmpjes (echte roven en ontsnappingen, metalen figuren, stem: Kokoro `am_michael`) en post ze automatisch op YouTube Shorts, Instagram en TikTok. Zelfde opzet als Shorts Autopilot.

Dashboard: https://milandevlieger.github.io/gilt-files/

## Hoe een nacht verloopt (`.github/workflows/night.yml`)
1. **stories** (Linux, kent alleen de Claude-sleutel): Claude zoekt ware verhalen, schrijft ze met bronnen, `story_check.py` keurt ze, Michael leest ze voor.
2. **direct** (Mac, kent alleen de Claude-sleutel): Claude regisseert de film, bekijkt contactvellen en verbetert tot `film.mjs check` slaagt.
3. **draw** (Mac, geen sleutels): tekent de film op 1080x1920. Mac omdat alleen daar een grafische kaart is: een film duurt er minuten in plaats van uren.
4. **finish** (Linux, geen sleutels): muziek, effecten en metingen (geluidssterkte, sprongen, stilstand).
5. **queue** (schrijfrecht op deze repo, geen Claude of Buffer): clip in de wachtrij. `sync.yml` kent alleen de Buffer-sleutel en post.

`Keten testen` draait alles behalve Claude met de voorbeeldfilm. De stemmodellen worden tijdens de run gedownload en staan niet in de repo.

## YouTube
Buffer mag met een gratis account één clip per dag op YouTube zetten. Elke clip krijgt van de nachtploeg een score; de beste opent de dag (09:00) en gaat ook naar YouTube. De andere staan in de app onder "Zelf op YouTube posten". Instagram en TikTok krijgen alles vanzelf.

## Veiligheid
- Nooit dubbel: een post wordt pas vergeten als Buffer zelf, op nummer gevraagd, zegt dat hij weg is. Geeft Buffer een onvolledige lijst, dan wordt er niets nieuws gemaakt.
- Er wordt alleen gepost op Buffer-accounts met het ingestelde woord (standaard `gilt`) in de naam, zodat clips nooit op een ander kanaal belanden.
- Sleutels staan als repository secrets: `BUFFER_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN`.

## Waar staat wat
Wachtrij en instellingen: branch `data`. Voorbeelden: branch `previews`. Volledige video's: Releases `clips-JJJJ-MM`.

## Proberen
```
npm test
node tools/mock.mjs   # http://localhost:4173/?api=http://localhost:4173/gh
```

## Licenties
Eigen code: MIT (`LICENSE`). Herkomst en licenties van de studio: `studio/NOTICE.md`. Remotion heeft een eigen licentie (gratis voor personen en kleine bedrijven).
