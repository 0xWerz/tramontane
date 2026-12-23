"""Everything that is printed on or moulded into the S15. Three sheets of 1024: the walls of its tyres, the cabin's labels and the race display's fixed face, and the stickers with the display's figures. Every name on them is invented.
usage: uv run --with pillow --with numpy --with fonttools --with brotli tools/s15-skins.py <font.woff2> <public/assets/car>"""
import sys, io, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
f = TTFont(sys.argv[1]); f.flavor = None; raw = io.BytesIO(); f.save(raw); O = sys.argv[2]
def font(size, w=800): t = ImageFont.truetype(io.BytesIO(raw.getvalue()), size); t.set_variation_by_axes([w]); return t
def text(size, s, at, w=800, col=255, mode='L', stretch=1., slant=0., track=0, box=(1024, 1024), k=3):
    """Drawn three times too large and shrunk, so edges are clean. at: middle."""
    t = font(size * k, w); wide = sum(t.getlength(c) + track * k for c in s) - track * k; im = Image.new('L', (int(wide) + 40 * k, int(size * 1.5 * k))); d = ImageDraw.Draw(im); x = 20 * k
    for c in s: d.text((x, im.height / 2), c, 255, t, anchor='lm'); x += t.getlength(c) + track * k
    if slant: im = im.transform(im.size, Image.AFFINE, (1, slant, -slant * im.height / 2, 0, 1, 0), Image.BICUBIC)
    im = im.resize((max(1, int(im.width / k * stretch)), im.height // k), Image.LANCZOS); o = Image.new('L', box); o.paste(im, (int(at[0] - im.width / 2), int(at[1] - im.height / 2))); return o
save = lambda im, n, q=92: im.save(f'{O}/{n}.webp', quality=q, method=6)
# ---- tyre walls: front tyre on the upper row, rear on the lower; each row is 90 degrees of the way round, 11 cm from the bead (top) to the shoulder
o = np.zeros((1024, 1024, 3), np.uint8); H, W = 448, 1024; v = (np.arange(H) / H)[:, None] * np.ones((1, W)); S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for r, size in enumerate(('245/40 R18 97Y', '285/35 R19 103Y')):
    flat = lambda im: np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(.8)), float) / 255; big = flat(text(168, 'GARRIGUE', (292, 205), 900, stretch=.60, slant=.18, box=(W, H), track=6)); small = flat(text(74, 'SEMI SLICK', (752, 170), 800, stretch=.62, slant=.18, box=(W, H), track=4)); num = flat(text(62, size, (760, 262), 700, stretch=.70, box=(W, H), track=3)); tiny = flat(text(26, 'TREADWEAR 100  TRACTION AA  RADIAL TUBELESS   MAX LOAD 730 KG', (512, 372), 600, stretch=.95, box=(W, H), track=2))
    x = np.arange(W)[None] / W; band = S(.20, .22, v) * S(.70, .68, v); fine = .5 + .5 * np.sin(x * 2 * math.pi * 170 + v * 40); h = .95 * np.maximum(big, small) + .55 * num + .30 * tiny + .22 * fine * band * (1 - np.clip(np.maximum(big, np.maximum(small, num)) * 1.5, 0, 1)); h += .7 * (np.exp(-((v - .055) / .012) ** 2) + np.exp(-((v - .10) / .006) ** 2) * .5 + np.exp(-((v - .17) / .006) ** 2) * .6 + np.exp(-((v - .73) / .005) ** 2) * .6 + np.exp(-((v - .77) / .004) ** 2) * .4)
    lug = S(.42, .5, np.abs(((x * (36 + r) / 4) % 1) - .5)) ; h -= .9 * lug * S(.90, .97, v); mm, dy = 2050 / 4 / W, 116 / H; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * mm); gy = np.gradient(h, axis=0) / dy; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); q = np.round((n * .5 + .5) * 255); q[..., 2] = np.clip((big * .95 + small * .95) * 255, 0, 255); q = q.astype(np.uint8); o[r * 512:(r + 1) * 512] = np.concatenate([np.repeat(q[:1], 32, 0), q, np.repeat(q[-1:], 32, 0)])
save(Image.fromarray(o), 's15_side', 94)
# ---- labels and the display's fixed face
im = Image.new('RGB', (1024, 1024), (7, 7, 8)); put = lambda m, col: im.paste(Image.new('RGB', im.size, col), (0, 0), m); d = ImageDraw.Draw(im); px = lambda x: 512 + x / .216 * 1024
W1, W2 = (232, 232, 226), (150, 150, 146)
for i, s in enumerate(('IGNITION', 'FUEL PUMP', 'WATER PUMP', 'FANS', 'LIGHTS', 'ANTI-LAG')): put(text(23, s, (px(-.0875 + i * .035), 46), 700, track=0), W1); put(text(17, 'ON', (px(-.0875 + i * .035) - 48, 118), 600), W2)
for i, s in enumerate(('BOOST', 'BRAKE BIAS', 'ENGINE MAP', 'WIPER')):
    x = px(-.0875 + i * .035); put(text(22, s, (x, 492), 700), W1)
    for k in range(9): a = math.radians(225 - k * 33.75); d.line([(x + math.cos(a) * 60, 392 - math.sin(a) * 60), (x + math.cos(a) * 70, 392 - math.sin(a) * 70)], W2 if k % 4 else W1, 3)
put(text(28, 'START', (px(.066), 482), 800), W1); d.rounded_rectangle((8, 8, 1016, 504), 26, outline=(70, 70, 68), width=3); d.line([(30, 262), (994, 262)], (50, 50, 49), 2)
d.rectangle((0, 512, 512, 768), (196, 12, 10)); d.rectangle((0, 560, 512, 720), (236, 236, 230)); put(text(58, 'FIRE', (150, 610), 900), (190, 12, 10)); put(text(30, 'EXTINGUISHER', (150, 662), 800), (30, 30, 30)); put(text(19, 'AFFF 2.25 L    A B', (150, 696), 600), (60, 60, 60)); put(text(58, 'FIRE', (400, 610), 900), (190, 12, 10)); put(text(19, 'PULL PIN', (400, 652), 700), (40, 40, 40)); put(text(19, 'SQUEEZE LEVER', (400, 678), 700), (40, 40, 40))
d.rectangle((512, 512, 1024, 768), (14, 14, 15)); d.rectangle((524, 524, 1012, 756), outline=(120, 120, 116), width=2); put(text(54, 'VAUCLUSE', (768, 584), 900, slant=.2), (240, 240, 235)); put(text(26, 'ENGINE CONTROL  M8', (768, 640), 700), (210, 90, 40)); put(text(18, '8 CH IGN   8 CH INJ   CAN 1 MBIT   IP67', (768, 684), 500), (160, 160, 158)); put(text(18, 'SN 0326-1500', (768, 716), 500), (160, 160, 158))
d.rectangle((0, 768, 512, 1024), (168, 168, 166)); d.rectangle((14, 782, 498, 1010), outline=(60, 60, 60), width=3); put(text(44, 'TRAMONTANE', (256, 820), 900, track=4), (28, 28, 30)); put(text(24, 'CHASSIS   S15 - 003', (256, 872), 700), (40, 40, 42)); put(text(24, 'ENGINE   3.4 L   900 PS', (256, 908), 700), (40, 40, 42)); put(text(20, 'BUILT IN THE VALLEY   2026', (256, 950), 600), (60, 60, 62)); put(text(18, 'KEEP CLEAR OF ROTATING PARTS', (256, 984), 600), (90, 40, 30))
# the display, 512 by 256: only what never changes
X, Y = 512, 768; d.rectangle((X, Y, 1024, 1024), (4, 5, 7)); d.line([(X + 176, Y + 74), (X + 176, Y + 244)], (52, 56, 62), 2); d.line([(X + 336, Y + 74), (X + 336, Y + 244)], (52, 56, 62), 2); d.line([(X + 10, Y + 158), (X + 170, Y + 158)], (52, 56, 62), 2); d.line([(X + 342, Y + 158), (X + 502, Y + 158)], (52, 56, 62), 2); G = (128, 136, 146)
for s, x, y in (('km/h', 90, 142), ('rpm', 90, 230), ('GEAR', 256, 90), ('WATER °C', 422, 142), ('BOOST bar', 422, 230)): put(text(17, s, (X + x, Y + y), 600), G)
for k in range(10): put(text(15, str(k), (X + 16 + k * 480 / 9.0, Y + 60), 600), (200, 60, 40) if k > 7 else G)
save(im, 's15_label', 94)
# ---- stickers, with their own see-through edges, and the figures of the display in one row
A = np.zeros((1024, 1024, 4), np.uint8); A[..., :3] = 128
def ink(m, col): a = np.asarray(m, float)[..., None] / 255; old = A[..., 3:].astype(float) / 255; new = a + old * (1 - a); A[..., :3] = np.round(np.where(new > 0, (np.array(col) * a + A[..., :3] * old * (1 - a)) / np.maximum(new, 1e-6), np.array(col))); A[..., 3:] = np.round(new * 255)
def block(box, col, r=0): m = Image.new('L', (1024, 1024)); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255); ink(m, col)
WH, BK, CO = (240, 239, 234), (14, 14, 15), (226, 92, 44)
block((0, 0, 1023, 127), (6, 6, 7)); ink(text(92, 'TRAMONTANE', (512, 62), 900, track=16, slant=.0), WH)
for i, c in enumerate('0123456789NR.-'): ink(text(78, c, (36 + i * 72, 192), 800), WH)
rows = [ # name, middle, size, weight, colour, slant, tracking, stretch
    ('GARRIGUE', (256, 304), 96, 900, WH, .22, 2, .92), ('TYRES', (256, 366), 30, 700, WH, .22, 22, 1.), ('GARRIGUE', (768, 304), 96, 900, BK, .22, 2, .92), ('TYRES', (768, 366), 30, 700, BK, .22, 22, 1.),
    ('CIGALE', (180, 446), 82, 900, BK, 0, 3, 1.), ('BRAKES', (180, 496), 26, 700, BK, 0, 20, 1.), ('VAUCLUSE', (552, 446), 62, 800, BK, .2, 3, .95), ('ENGINE CONTROL', (560, 492), 24, 600, BK, .2, 9, 1.), ('MISTRAL', (874, 440), 60, 900, BK, 0, 2, .95), ('TURBO', (874, 488), 34, 800, CO, 0, 18, 1.),
    ('CIGALE', (180, 574), 82, 900, WH, 0, 3, 1.), ('BRAKES', (180, 624), 26, 700, WH, 0, 20, 1.), ('VAUCLUSE', (552, 574), 62, 800, WH, .2, 3, .95), ('ENGINE CONTROL', (560, 620), 24, 600, WH, .2, 9, 1.), ('MISTRAL', (874, 568), 60, 900, WH, 0, 2, .95), ('TURBO', (874, 616), 34, 800, CO, 0, 18, 1.),
    ('LAVANDE', (180, 702), 62, 300, BK, 0, 8, 1.), ('OIL', (180, 748), 26, 600, BK, 0, 26, 1.), ('CAUSSE', (520, 702), 70, 900, BK, -.16, 1, 1.05), ('SUSPENSION', (520, 750), 24, 700, BK, 0, 13, 1.), ('LAVANDE', (850, 702), 62, 300, WH, 0, 8, 1.), ('OIL', (850, 748), 26, 600, WH, 0, 26, 1.)]
for s, at, size, w, col, sl, tr, st in rows: ink(text(size, s, at, w, stretch=st, slant=sl, track=tr), col)
block((8, 780, 240, 1012), WH, 18); ink(text(228, '15', (123, 902), 900, stretch=.92, track=-4), BK) # the number a marshal reads
block((262, 780, 640, 880), BK, 8); ink(text(46, 'TRAMONTANE', (451, 818), 900, track=3), WH); ink(text(23, 'DRIFT SERIES   VALLEY ROUND', (451, 858), 600, track=1), CO)
ink(text(40, 'S. MAZET', (360, 930), 800, track=2), BK); ink(text(26, 'O+', (520, 932), 800), (200, 20, 20)); ink(text(40, 'S. MAZET', (360, 984), 800, track=2), WH); ink(text(26, 'O+', (520, 986), 800), (230, 60, 50))
m = Image.new('L', (1024, 1024)); g = ImageDraw.Draw(m); g.polygon([(760, 800), (840, 940), (680, 940)], fill=255); ink(m, (30, 90, 200)); m = Image.new('L', (1024, 1024)); g = ImageDraw.Draw(m); g.polygon([(766, 838), (742, 884), (760, 884), (748, 922), (784, 872), (764, 872), (780, 838)], fill=255); ink(m.filter(ImageFilter.GaussianBlur(.7)), (250, 60, 30)); block((880, 800, 1000, 920), (200, 20, 16), 60); ink(text(96, 'E', (940, 862), 900), WH) # where to cut the power, where to pull for the extinguisher
m = Image.new('L', (1024, 1024)); g = ImageDraw.Draw(m); g.polygon([(680, 970), (960, 970), (960, 952), (1010, 986), (960, 1018), (960, 1002), (680, 1002)], fill=255); ink(m, (200, 24, 18)); ink(text(24, 'TOW', (790, 987), 800, track=6), WH)
Image.fromarray(A, 'RGBA').save(f'{O}/s15_decal.webp', quality=94, method=6, exact=True)
