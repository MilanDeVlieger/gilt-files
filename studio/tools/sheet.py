import sys, os
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
im = [Image.open(f).convert("RGB") for f in files]; w, h = im[0].size; cols = min(cols, len(im)); rows = -(-len(im) // cols)
s = Image.new("RGB", (cols * w, rows * h))
for i, (q, f) in enumerate(zip(im, files)):
    if os.environ.get("STUDIO_JUDGE"):  # a machine's first look: nothing to see, or burnt out
        g = q.convert("L").histogram(); n = sum(g); bright = sum(g[60:]) / n; burnt = sum(g[248:]) / n
        if bright < 0.035: print(f"DARK frame {int(os.path.basename(f)[:5])}: only {bright * 100:.1f} % of the picture is visible on a phone; more light on the subject")
        if burnt > 0.12: print(f"BURNT frame {int(os.path.basename(f)[:5])}: {burnt * 100:.0f} % is pure white; halve the lamp that hits it")
    x, y = i % cols * w, i // cols * h; s.paste(q, (x, y)); os.environ.get("NOLABEL") or ImageDraw.Draw(s).text((x + 6, y + 4), os.path.basename(f)[:5], fill=(255, 230, 60))
s.save(out, quality=88)
