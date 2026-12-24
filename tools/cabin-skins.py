"""What the inside of the 240Z is covered in, and everything printed in there. Six materials, each one square picture that repeats: the way the surface leans in red and green, how rough it is in blue, how deep in alpha. One sheet of print. Every name on it is invented.
Scans from ambientCG and Poly Haven, both CC0.   usage: uv run --with pillow --with numpy --with fonttools --with brotli tools/cabin-skins.py <art/source/cabin> <font.woff2> <public/assets/car>"""
import sys, io, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
S, FT, O = sys.argv[1:4]; f = TTFont(FT); f.flavor = None; raw = io.BytesIO(); f.save(raw)
load = lambda n, k, mode: np.asarray(Image.open(f'{S}/{n}/{n}_1K-PNG_{k}.png').convert(mode).resize((1024, 1024), Image.LANCZOS), float) / 255
def tall(n): im = Image.open(f'{S}/{n}/{n}_1K-PNG_Displacement.png'); a = np.asarray(im, float); a = a / (65535 if a.max() > 255 else 255); a = a if a.ndim == 2 else a[..., 0]; return (a - np.percentile(a, 1)) / (np.percentile(a, 99) - np.percentile(a, 1))
def sheet(n, out, k=1., rough=(0., 1.), q=84):
    """k: how much of the lean to keep; rough: what the scan's own roughness is moved to (middle, spread)."""
    N = load(n, 'NormalGL', 'RGB') * 2 - 1; N[..., :2] *= k; r = load(n, 'Roughness', 'L'); r = np.clip(rough[0] + (r - r.mean()) * rough[1], 0, 1); h = np.clip(tall(n), .02, 1); im = np.stack([N[..., 0] * .5 + .5, N[..., 1] * .5 + .5, r, h], -1); Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{O}/{out}.webp', quality=q, method=6, alpha_quality=60, exact=True); print(out, 'rough', round(float(r.mean()), 2), 'lean', round(float(np.abs(N[..., :2]).mean()), 3))
sheet('Leather037', 'cab_vinyl', 1., (.50, .8)); sheet('Leather030', 'cab_hide', 1., (.42, .9)); sheet('Fabric061', 'cab_basket', 1., (.52, .8)); sheet('Leather034C', 'cab_quilt', 1., (.46, .8)); sheet('Carpet012', 'cab_pile', 1., (.93, .5))
Image.open(f'{S}/rosewood/c.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(f'{O}/cab_wood.webp', quality=86, method=6)
# ---- the print
K = 3; W = 1024; im = Image.new('RGBA', (W * K, W * K), (0, 0, 0, 255)); d = ImageDraw.Draw(im); PLATE, INK = (37, 37, 38, 255), (222, 219, 208, 255)
def font(size, w=600): t = ImageFont.truetype(io.BytesIO(raw.getvalue()), int(size * K)); t.set_variation_by_axes([w]); return t
def say(s, x, y, size, w=600, col=INK, track=0., anchor='mm', turn_=0, slant=0.):
    t = font(size, w); wide = sum(t.getlength(c) + track * K for c in s) - track * K; g = Image.new('RGBA', (int(wide) + 60, int(size * 1.7 * K)), col[:3] + (0,)); e = ImageDraw.Draw(g); X = 30
    for c in s: e.text((X, g.height / 2), c, col, t, anchor='lm'); X += t.getlength(c) + track * K
    if slant: g = g.transform(g.size, Image.AFFINE, (1, slant, -slant * g.height / 2, 0, 1, 0), Image.BICUBIC)
    if turn_: g = g.rotate(turn_, Image.BICUBIC, True)
    ox = {'m': g.width / 2, 'l': 30, 'r': g.width - 30}[anchor[0]]; im.alpha_composite(g, (max(0, int(x * K - ox)), max(0, int(y * K - g.height / 2))))
R = lambda a, b, c, e, col: d.rectangle([v * K for v in (a, b, c, e)], fill=col); L = lambda p, col, w: d.line([(x * K, y * K) for x, y in p], fill=col, width=int(w * K), joint='curve')
# heater: 216 by 54 mm on 1024 by 256; the three slots run from x = 347 to 850 at y = 91, 169 and 247
R(0, 0, 1024, 256, PLATE); mm = 1024 / 216; cy = 128; slot = lambda i: cy - (19.5 - i * 16.5) * mm
for i, (a, b, c) in enumerate((('OFF', 'HEAT', 'DEF'), ('COOL', '', 'HOT'), ('VENT', '', 'ROOM'))):
    y = slot(i) + 4.0 * mm; say(a, 408, y + 6, 21); say(c, 846, y + 6, 21); b and say(b, 626, y + 6, 21); L([(470 if len(a) > 3 else 456, y + 6), (566 if b else 790, y + 6)], (150, 148, 140, 255), 2); b and L([(690, y + 6), (800, y + 6)], (150, 148, 140, 255), 2)
fx, fy = 512 - 78 * mm, cy - 3 * mm + 0
for a, s in ((-140, '0'), (-100, '1'), (-60, '2'), (-20, '3')): q = math.radians(a); say(s, fx + math.cos(q) * 21.5 * mm, fy + math.sin(q) * 21.5 * mm, 22, 700)
say('FAN', fx, fy + 24.2 * mm, 20)
# radio: 93 by 23.2 mm on 512 by 128
R(0, 256, 512, 384, (12, 14, 12, 255)); G = (236, 214, 150, 255)
for i, s in enumerate(('88', '92', '96', '100', '104', '108')): x = 58 + i * 82; say(s, x, 284, 23, 600, G); L([(x, 302), (x, 312)], G, 2.4)
for i in range(26): x = 58 + i * 16.4; L([(x, 306), (x, 312)], G, 1.4)
for i, s in enumerate(('53', '60', '70', '90', '120', '160')): x = 58 + i * 82; say(s, x, 350, 23, 600, G); L([(x, 324), (x, 334)], G, 2.4)
L([(40, 318), (484, 318)], (200, 60, 30, 255), 2); say('FM', 27, 284, 17, 700, G); say('AM', 27, 350, 17, 700, G); say('MHz', 489, 318, 13, 600, G) if False else None
# the badge on the glove box, letters of bright metal on black: alpha tells metal from paint
R(0, 448, 512, 512, (20, 20, 21, 255)); say('TRAMONTANE', 256, 480, 47, 800, (214, 214, 216, 90), 9., slant=.22); L([(26, 508), (486, 508)], (214, 214, 216, 90), 2.4)
# the boss of the wheel: a compass rose, the wind's own sign
cx, cy2 = 128, 640; R(0, 512, 256, 768, (28, 28, 29, 255)); d.ellipse([(cx - 122) * K, (cy2 - 122) * K, (cx + 122) * K, (cy2 + 122) * K], fill=(24, 24, 25, 255), outline=(200, 200, 202, 90), width=int(2.2 * K)); d.ellipse([(cx - 84) * K, (cy2 - 84) * K, (cx + 84) * K, (cy2 + 84) * K], outline=(200, 200, 202, 90), width=int(2.6 * K))
for k in range(8):
    a = math.radians(k * 45 - 90); l = 72 if k % 2 == 0 else 40; b = 12 if k % 2 == 0 else 9; tip = (cx + math.cos(a) * l, cy2 + math.sin(a) * l)
    for sgn, col in ((1, (206, 206, 208, 90)), (-1, (96, 96, 98, 90))): p = [(cx, cy2), (cx + math.cos(a + sgn * .785) * b * 1.4142, cy2 + math.sin(a + sgn * .785) * b * 1.4142), tip]; d.polygon([(x * K, y * K) for x, y in p], fill=col)
for i, c in enumerate('TRAMONTANE'): a = math.radians(-90 + (i - 4.5) * 15.5); say(c, cx + math.cos(a) * 103, cy2 + math.sin(a) * 103, 21, 700, (206, 206, 208, 255), turn_=-(math.degrees(a) + 90))
# the pattern on the gear knob
R(256, 512, 384, 640, (30, 30, 31, 255)); d.ellipse([257 * K, 513 * K, 383 * K, 639 * K], fill=(16, 16, 17, 255), outline=(180, 180, 182, 90), width=2 * K); sx, sy = 320, 576
for x in (-26, 0, 26): L([(sx + x, sy - 20), (sx + x, sy + (20 if x < 27 else 0))], INK, 3.4)
L([(sx - 26, sy), (sx + 26, sy)], INK, 3.4)
for s, x, y in (('1', -26, -34), ('3', 0, -34), ('5', 26, -34), ('2', -26, 35), ('4', 0, 35), ('R', 26, 35)): say(s, sx + x, sy + y, 21, 700)
# beside the choke
R(512, 512, 576, 768, (37, 37, 39, 255)); say('CHOKE', 544, 640, 30, 650, turn_=90, track=3)
# tapes: paper labels, written on by hand
import random; random.seed(7); hands = [('for the road', 'side A', (226, 214, 184), (150, 40, 30)), ('H. - night songs', 'side B', (214, 216, 206), (40, 70, 110)), ('do not tape over', 'side A', (232, 222, 196), (60, 90, 60)), ('', '', (220, 214, 196), (120, 90, 40))]
script = None
for p in ('/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf', '/System/Library/Fonts/Noteworthy.ttc'):
    try: script = p; ImageFont.truetype(p, 20); break
    except OSError: script = None
for i, (t, u, bg, bar) in enumerate(hands):
    x0, y0 = 512 + 256 * (i % 2), 768 + 128 * (i // 2); R(x0, y0, x0 + 256, y0 + 128, (18, 18, 19, 255)); d.rounded_rectangle([(x0 + 8) * K, (y0 + 8) * K, (x0 + 248) * K, (y0 + 96) * K], 6 * K, fill=bg + (255,)); R(x0 + 8, y0 + 40, x0 + 248, y0 + 50, bar + (255,)); [L([(x0 + 18, y0 + y), (x0 + 238, y0 + y)], (150, 146, 134, 255), .8) for y in (33, 64, 78)]
    if t and script: h = ImageFont.truetype(script, 27 * K); d.text(((x0 + 20) * K, (y0 + 34) * K), t, (28, 34, 74, 255), h, anchor='ls'); d.text(((x0 + 22) * K, (y0 + 77) * K), u, (28, 34, 74, 255), ImageFont.truetype(script, 17 * K), anchor='ls')
    d.rounded_rectangle([(x0 + 72) * K, (y0 + 56) * K, (x0 + 184) * K, (y0 + 90) * K], 10 * K, fill=(12, 12, 13, 255))
    for q in (96, 160): d.ellipse([(x0 + q - 12) * K, (y0 + 61) * K, (x0 + q + 12) * K, (y0 + 85) * K], fill=(196, 194, 186, 255)); d.ellipse([(x0 + q - 6) * K, (y0 + 67) * K, (x0 + q + 6) * K, (y0 + 79) * K], fill=(16, 16, 17, 255))
im = im.resize((W, W), Image.LANCZOS); im.save(f'{O}/cab_print.webp', quality=92, method=6, alpha_quality=90, exact=True); im.convert('RGB').save(sys.argv[4] if len(sys.argv) > 4 else '/dev/null', 'PNG') if len(sys.argv) > 4 else None
