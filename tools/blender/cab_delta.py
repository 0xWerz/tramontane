"""The inside of the Lancia: dashboard with its eight round dials, centre console, pedals, door cards, and what a rally crew adds. The model's own plain dash stays behind as the bulkhead. Metres, game axes: x to the car's left (the driver's side), y up, z forwards."""
import math
import numpy as np
from shop import Shop, turn, unit; PI = math.pi
FACE = np.array([0, .26, -.9656]); LIFT = np.array([0, .9656, .26]); LOOK = np.stack([[-1, 0, 0], LIFT, FACE], 1) # the dials' own axes: right, up and towards the driver, as the driver sees them
ACROSS = turn('Y', 90); SPOTS = [(0, .036, .0185), (-.146, .029, .0215), (-.146, -.029, .0215), (.146, .029, .0215), (.146, -.029, .0215), (0, -.036, .0185)] # boost, oil heat, oil pressure, water, volts, fuel: the order they are painted in dash.ts
def soft(poly, r, n=5):
    """An outline with its corners rounded."""
    out = []; k = len(poly); poly = [np.array(p, float) for p in poly]
    for i in range(k):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % k]; q = r[i] if np.ndim(r) else r; e = min(q, np.linalg.norm(a - b) * .48, np.linalg.norm(c - b) * .48); p0, p1 = b + unit(a - b) * e, b + unit(c - b) * e; out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1) for t in np.linspace(0, 1, n)] if e > 1e-5 else [tuple(b)]
    return out
def slab(w, h, r=.008): return soft([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r)
def needle(car, i, p):
    """Lying at nought, which is where the game starts turning it from."""
    s = Shop(car, f'needle{i}'); a = 216 * PI / 180
    with s.at(p, LOOK): s.prism([(math.cos(a) * u - math.sin(a) * v, math.sin(a) * u + math.cos(a) * v) for u, v in ((-.010, -.0013), (.036, -.0005), (.036, .0005), (-.010, .0013))], .0012, 'needle', bevel=.0003, seg=1)
def cab(car, cen, ax, wheel):
    s = Shop(car); hub = cen + np.array([0, .06, .16]); X = cen[0]
    run = lambda sec, x0, x1, m, r=.012, bevel=.004: s.prism([(-z, y) for z, y in soft(sec, r)], abs(x1 - x0), m, ((x0 + x1) / 2, 0, 0), ACROSS, bevel)
    # ---- the dash itself: a padded roll, a flat face set back under it, a knee roll. Behind the wheel it gives way to the dials
    main = [(.845, .905), (.845, .916), (.80, .926), (.70, .950), (.60, .953), (.583, .936), (.592, .916), (.616, .908), (.616, .752), (.585, .742), (.578, .715), (.592, .690), (.640, .655), (.80, .66)]; gap = [(.845, .905), (.845, .916), (.80, .926), (.735, .940), (.690, .940), (.690, .800), (.618, .790), (.590, .765), (.578, .715), (.592, .690), (.640, .655), (.80, .66)]
    run(main, .553, .662, 'trim'); run(main, -.662, .127, 'trim'); run(gap, .125, .555, 'trim')
    # ---- the dials
    with s.at(hub, LOOK):
        s.prism(slab(.400, .134, .016), .010, 'black', (0, 0, -.0102), bevel=.0015); w, h, t = .215, .078, .012; s.prism(soft([(-w, -h), (-w, h), (w, h), (w, -h), (w - t, -h), (w - t, h - t), (-w + t, h - t), (-w + t, -h)], [.004, .030, .030, .004, .003, .020, .020, .003]), .062, 'trim', (0, 0, .004), bevel=.004); s.box((2 * w - .006, .014, .050), (0, -h + .002, -.002), 'trim', bevel=.005)
        def dial(x, y, r, uv, m='black'):
            a = np.arange(41) / 40 * 2 * PI; P, U = [], []
            for k in range(40):
                for q, e in ((0, 0), (math.cos(a[k]), math.sin(a[k])), (math.cos(a[k + 1]), math.sin(a[k + 1]))): P.append((x + q * r, y + e * r, -.0042)); U.append(uv(q, e))
            s.soup(np.array(P), np.tile([0, 0, 1.], (120, 1)), 'dial', np.array(U)); s.lathe([(r - .0006, 0), (r + .0002, .0050), (r + .0016, .0062), (r + .0030, .0058), (r + .0038, .0040), (r + .0040, 0)], m, (x, y, -.0052), (0, 0, 1), 44)
        for i in (0, 1): x = -.07 + .14 * i; dial(x, 0, .046, lambda q, e, i=i: (.625 + i * .25 + q * .125, .25 - e * .25)); s.lathe([(.0062, 0), (.0062, .0062), (.0050, .0074), (0, .0076)], 'black', (x, 0, -.0042), (0, 0, 1), 20)
        for i, (x, y, r) in enumerate(SPOTS): dial(x, y, r, lambda q, e, i=i: ((i + .5) / 8 + q / 16, .875 - e * .125))
        for i, m in enumerate(('red', 'signal', 'olive', 'blue', 'red')): s.lathe([(.0034, 0), (.0034, .0012), (.0022, .0020), (0, .0022)], m, (-.024 + .012 * i, -.0605, -.0052), (0, 0, 1), 14)
    for i, dx in enumerate((.07, -.07)): needle(car, i, hub + np.array([dx, 0, 0]))
    # ---- air: a frame, slats that lean, and the little wheel at the side
    for x, w in ((.607, .078), (.063, .104), (-.054, .104), (-.607, .078)):
        with s.at((x, .868, .6155), turn('Y', 180)):
            o, q = slab(w, .062, .008), slab(w - .012, .050, .005); n = len(o); s.mesh([(a, b, d) for ring, d in ((o, 0), (o, .006), (q, .0075), (q, -.02)) for a, b in ring], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)], 'black'); s.box((w - .010, .048, .002), (0, 0, -.004), 'soot', bevel=0)
            for k in range(5): s.box((w - .012, .0016, .013), (0, -.0190 + .0095 * k, .002), 'black', turn('X', 24), .0005, 1)
            s.box((.004, .012, .010), (0, 0, .008), 'trim', bevel=.0012)
    # ---- in front of the co-driver: glove box, grab handle, and the trip meter that reads the metres to the next corner
    s.box((.400, .088, .010), (-.365, .796, .6135), 'black', bevel=.004); s.box((.060, .016, .010), (-.365, .826, .606), 'trim', bevel=.003); s.lathe([(.007, 0), (.007, .004), (.0055, .005), (0, .005)], 'chrome', (-.365, .797, .6085), (0, 0, -1), 16); s.tube([(-.49, .900, .606), (-.487, .900, .572), (-.44, .900, .560), (-.30, .900, .560), (-.253, .900, .572), (-.25, .900, .606)], .0085, 'rubber', 12)
    with s.at((-.36, .990, .690), turn('Y', 180) @ turn('X', -14)):
        s.box((.190, .062, .070), (0, 0, 0), 'black', bevel=.004); s.box((.170, .040, .003), (0, .006, .0355), 'soot', bevel=.001)
        for x in (-.042, .042):
            s.box((.070, .022, .002), (x, .010, .0372), 'under', bevel=.0005, seg=1)
            for k in range(4): # the figures: 0 0 0 0 before the start
                for (dx, dy, sx, sy) in ((0, .0065, .0070, .0014), (0, -.0065, .0070, .0014), (-.0040, 0, .0014, .0120), (.0040, 0, .0014, .0120)): s.box((sx, sy, .0006), (x - .0235 + .0155 * k + dx, .010 + dy, .0384), 'needle', bevel=0)
        for k in range(5): s.lathe([(.0052, 0), (.0052, .006), (.0040, .0075), (0, .0078)], 'red' if k == 2 else 'white', (-.066 + .033 * k, -.0225, .035), (0, 0, 1), 14)
        for x in (-.075, .075): s.rod((x, -.030, 0), (x, -.066, .004), .005, 'zinc', 10)
    # ---- the middle: tunnel, console with radio and heater, gear lever, handbrake
    s.box((.200, .175, .98), (0, .487, .135), 'mat', bevel=.022, seg=3); run([(.64, .775), (.590, .775), (.560, .655), (.470, .610), (.190, .594), (.165, .560), (.64, .560)], -.108, .108, 'trim', [.004, .010, .030, .03, .014, .004, .004], .006); tilt = math.atan2(.030, .120)
    with s.at((0, .717, .5745), np.stack([[-1, 0, 0], [0, math.cos(tilt), math.sin(tilt)], [0, math.sin(tilt), -math.cos(tilt)]], 1)):
        s.box((.182, .052, .010), (0, .026, .001), 'black', bevel=.003); s.box((.082, .017, .003), (.004, .036, .0062), 'under', bevel=.0008); s.box((.036, .0055, .0008), (.004, .036, .0080), 'amber', bevel=0)
        for x in (-.072, .076): s.lathe([(.0125, 0), (.0125, .010), (.0110, .0125), (.0098, .0118), (0, .0118)], 'trim', (x, .026, .006), (0, 0, 1), 28); s.box((.0012, .0070, .0010), (x, .032, .0182), 'white', bevel=0)
        for k in range(6): s.box((.0125, .0075, .005), (-.0335 + .015 * k, .013, .007), 'trim', bevel=.0012)
        s.box((.182, .040, .006), (0, -.026, .000), 'black', bevel=.0025)
        for k, x in enumerate((-.058, 0, .058)): s.lathe([(.0165, 0), (.0165, .003), (.0135, .004), (.0125, .0145), (.0112, .0165), (0, .0165)], 'trim', (x, -.026, .003), (0, 0, 1), 32); s.box((.0016, .0090, .0012), (x, -.019, .0197), 'white', turn('Z', (-40, 0, 55)[k]), 0)
    for k in range(6): s.box((.022, .013, .012), (-.075 + .030 * k, .7855, .6105), 'red' if k == 5 else 'black', turn('X', 12 if k % 2 else -12), .0025) # rocker switches
    s.lathe([(.050, 0), (.050, .004), (.045, .009), (.046, .016), (.037, .021), (.038, .028), (.029, .034), (.030, .041), (.020, .048), (.012, .062), (0, .063)], 'leather', (0, .600, .330), (0, 1, -.12), 28, 60.); s.rod((0, .645, .325), (.004, .745, .292), .0055, 'chrome', 14); s.lathe([(.007, -.018), (.012, -.014), (.0205, .004), (.0225, .014), (.0200, .025), (.0120, .031), (0, .032)], 'black', (.004, .752, .290), (.03, 1, -.30), 28, 60.); s.lathe([(.0095, 0), (.0095, .0010), (0, .0014)], 'white', (.0049, .783, .2807), (.03, 1, -.30), 20)
    s.prism(soft([(-.055, 0), (.055, 0), (.040, .026), (-.040, .030)], .008), .044, 'trim', (0, .572, -.115), ACROSS, .004); s.tube([(0, .585, -.115), (0, .612, -.02), (0, .628, .045)], .0095, 'chrome', 14, 5); s.tube([(0, .6165, -.004), (0, .634, .069), (0, .646, .118)], [.0135, .0150, .0135], 'leather', 16, 6); s.rod((0, .6455, .116), (0, .6500, .134), .0065, 'chrome', 14)
    # ---- the wheel's middle, and the stalks behind it
    P = wheel - cen; d = P @ ax; near = np.linalg.norm(P - np.outer(d, ax), axis=1); top = float(d[near < .05].max()); R = float(np.percentile(near, 97)) - .012; b = Shop(car, 'steer'); u = unit(np.cross(np.cross(ax, [0, 1, 0]), ax)); v = np.cross(ax, u); print('  wheel: hub stands', round(top, 3), 'rim', round(R, 3), 'leans', round(math.degrees(math.asin(ax[1]))))
    b.lathe([(.047, 0), (.047, .003), (.043, .005), (.034, .006), (.033, .012), (.030, .0155), (.018, .0180), (0, .0185)], 'black', cen + ax * (top - .001), ax, 40); b.lathe([(.0170, 0), (.0165, .0012), (0, .0018)], 'yellow', cen + ax * (top + .0168), ax, 28)
    for k in range(6): q = k / 6 * 2 * PI + .26; b.lathe([(.0036, 0), (.0036, .0022), (.0028, .0030), (.0016, .0030), (.0016, .0012), (0, .0012)], 'zinc', cen + ax * (top + .003) + (u * math.sin(q) + v * math.cos(q)) * .0400, ax, 12)
    for side, tip in ((1, 'black'), (-1, 'black')):
        a = cen - ax * .085 + np.array([side * .030, 0, 0]); e = cen - ax * .060 + np.array([side * .165, .012, 0]); s.rod(a, e, .0050, 'black', 12); s.tube([a + (e - a) * .62, a + (e - a) * .8, e + (e - a) * .04], [.0065, .0085, .0060], tip, 12, 4)
    # ---- pedals, hung from above; a plate for the heels, a place for the idle foot, one for both of the co-driver's
    for x, w, h, y in ((X + .095, .054, .056, .535), (X + .005, .058, .056, .535), (X - .085, .044, .100, .525)):
        with s.at((x, y, .578), turn('X', 0) @ np.stack([[-1, 0, 0], unit([0, .92, .39]), unit([0, .39, -.92])], 1)):
            s.box((w, h, .006), (0, 0, 0), 'alloy', bevel=.0018)
            for k in range(int(h / .011)): s.box((w - .012, .0036, .0030), (0, (k - (int(h / .011) - 1) / 2) * .011, .0038), 'rubber', bevel=.0008, seg=1)
        s.tube([(x, y, .583), (x, y + .055, .612), (x, y + .13, .640), (x, y + .16, .668)], .0062, 'black', 10, 5, flat=.7)
    s.box((.300, .003, .210), (X, .4215, .470), 'alloy', turn('X', 2), .001); s.box((.066, .150, .005), (X + .185, .480, .610), 'alloy', turn('X', 32), .0015)
    for sx in (1, -1): s.box((.470, .011, .640), (sx * .368, .4135, .330), 'mat', bevel=.005); s.box((.430, .0100, .40), (sx * .368, .4155, .330), 'cloth', bevel=.004)
    with s.at((-X, .490, .590), turn('X', 40)):
        s.box((.330, .200, .004), (0, 0, 0), 'alloy', bevel=.0015)
        for i in range(9):
            for j in range(5): s.box((.022, .0045, .0024), (-.140 + .035 * i, -.076 + .038 * j, -.0026), 'alloy', turn('Z', 45 if (i + j) % 2 else -45), .001, 1)
    s.lathe([(0, 0), (.030, .002), (.046, .016), (.048, .030), (.048, .235), (.044, .252), (.024, .268), (.016, .274), (.016, .288), (0, .288)], 'red', (-.215, .474, .300), (-1, 0, 0), 32); s.lathe([(.0487, 0), (.0487, .080)], 'white', (-.300, .474, .300), (-1, 0, 0), 32); s.box((.032, .034, .020), (-.516, .478, .300), 'black', bevel=.004); s.rod((-.516, .490, .300), (-.560, .500, .300), .006, 'black', 10)
    for x in (-.255, -.440): s.lathe([(.0492, 0), (.0500, .001), (.0500, .015), (.0492, .016)], 'zinc', (x, .474, .300), (-1, 0, 0), 32); s.box((.016, .030, .012), (x - .008, .4300, .300), 'zinc', bevel=.002)
    # ---- doors: a flat card with a cloth panel, a pull strap, the catch, the winder
    for sx, k in ((1, 'L'), (-1, 'R')):
        for nm, z0, z1 in (('door', -.215, .565), ('rdoor', -.985, -.375)):
            q = Shop(car, nm + k); face = lambda sec, x, t, m, r, bevel=.003: q.prism([(-z, y) for z, y in soft(sec, r)], t, m, (sx * x, 0, 0), ACROSS, bevel); lo = .455 if nm == 'door' else .60; face([(z0, lo), (z1, lo), (z1 - .02, .865), (z0, .872)], .6890, .008, 'trim', .02); face([(z0 + .04, .640), (z1 - .06, .640), (z1 - .075, .795), (z0 + .04, .800)], .6840, .006, 'cloth', .02); zc = z1 - .20; inn = sx * .679
            q.tube([(sx * .682, .815, zc + .13), (inn - sx * .012, .808, zc + .10), (inn - sx * .016, .803, zc), (inn - sx * .012, .808, zc - .10), (sx * .682, .815, zc - .13)], .0095, 'leather', 12, 6, flat=.55); q.box((.006, .034, .074), (sx * .6835, .835, z1 - .095), 'black', bevel=.0025); q.box((.005, .010, .046), (sx * .6790, .835, z1 - .090), 'chrome', bevel=.0018)
            q.lathe([(.024, 0), (.024, .005), (.019, .009), (0, .010)], 'black', (sx * .681, .600, zc), (-sx, 0, 0), 24); q.tube([(sx * .672, .600, zc), (sx * .664, .625, zc - .025), (sx * .662, .655, zc - .055)], [.0075, .0060, .0055], 'black', 10, 4); q.lathe([(.007, 0), (.0095, .006), (.0095, .022), (.0070, .027), (0, .028)], 'black', (sx * .664, .656, zc - .056), (-sx, 0, 0), 16)
            if nm == 'door':
                q.lathe([(.062, 0), (.062, .004), (.056, .007), (.052, .005), (0, .0045)], 'black', (sx * .685, .535, z1 - .115), (-sx, 0, 0), 36)
                for i in range(6): r = .010 + .0075 * i; q.lathe([(r, 0), (r + .0012, .0014), (r + .0030, .0014), (r + .0042, 0)], 'mesh', (sx * .6802, .535, z1 - .115), (-sx, 0, 0), 32)
    # ---- sun visors
    for sx in (1, -1): s.box((.300, .012, .085), (sx * .275, 1.262, .322), 'cloth', turn('X', 24), .005, 3); s.rod((sx * .425, 1.276, .285), (sx * .125, 1.276, .285), .004, 'black', 10) # folded up
