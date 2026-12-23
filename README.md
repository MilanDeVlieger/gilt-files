# Gilt Files

Maakt elke nacht drie misdaadfilmpjes (echte roven en ontsnappingen, metalen figuren, stem: Kokoro `am_michael`) en post ze automatisch op YouTube Shorts, Instagram en TikTok. Zelfde opzet als Shorts Autopilot.

Dashboard: https://milandevlieger.github.io/gilt-files/

## Stand
- Klaar: dashboard, planning, posten via Buffer, cijfers, eigen clips toevoegen, huisstijl (`brand/`).
- In opbouw: de nachtploeg. Tot die klaar is, werkt "Maak nu een clip" niet.

## Veiligheid
- Er wordt alleen gepost op Buffer-accounts met het ingestelde woord (standaard `gilt`) in de naam, zodat clips nooit op een ander kanaal belanden.
- Sleutels staan als repository secrets: `BUFFER_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN`.

## Waar staat wat
Wachtrij en instellingen: branch `data`. Voorbeelden: branch `previews`. Volledige video's: Releases `clips-JJJJ-MM`.

## Proberen
```
npm test
node tools/mock.mjs   # http://localhost:4173/?api=http://localhost:4173/gh
```
