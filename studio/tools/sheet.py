import sys, os
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
im = [Image.open(f).convert("RGB") for f in files]; w, h = im[0].size; cols = min(cols, len(im)); rows = -(-len(im) // cols)
s = Image.new("RGB", (cols * w, rows * h))
for i, (q, f) in enumerate(zip(im, files)):
    x, y = i % cols * w, i // cols * h; s.paste(q, (x, y)); os.environ.get("NOLABEL") or ImageDraw.Draw(s).text((x + 6, y + 4), os.path.basename(f)[:5], fill=(255, 230, 60))
s.save(out, quality=88)
