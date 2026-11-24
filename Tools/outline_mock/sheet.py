import sys, os
from PIL import Image, ImageDraw, ImageFont
# usage: sheet.py out.png pitch name1 name2 ...  (columns: ref, cage, outline, crease)
out, pitch, names = sys.argv[1], sys.argv[2], sys.argv[3:]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tiles')
cols = [('_0ref', 'the prop'), ('_p%s_1cage' % pitch, 'now: every edge'), ('_p%s_2outline' % pitch, 'outline only'), ('_p%s_4cagehid' % pitch, 'every edge, hidden ones faint'), ('_p%s_5outhid' % pitch, 'outline, hidden ones faint')]
tw, th = 560, 315
pad, head, lab = 6, 34, 150
try: f = ImageFont.truetype('arial.ttf', 22); fs = ImageFont.truetype('arial.ttf', 18)
except Exception: f = fs = ImageFont.load_default()
W = lab + len(cols) * (tw + pad); H = head + len(names) * (th + pad)
im = Image.new('RGB', (W, H), (24, 26, 30)); d = ImageDraw.Draw(im)
for j, (_, t) in enumerate(cols): d.text((lab + j * (tw + pad) + 8, 6), t, fill=(235, 235, 235), font=f)
for i, n in enumerate(names):
    y = head + i * (th + pad)
    d.text((8, y + th // 2 - 10), n, fill=(200, 200, 200), font=fs)
    for j, (suf, _) in enumerate(cols):
        p = os.path.join(D, n + suf + '.png')
        if os.path.exists(p): im.paste(Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS), (lab + j * (tw + pad), y))
im.save(out)
print(out, im.size)
