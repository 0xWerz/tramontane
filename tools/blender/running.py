"""Brakes and suspension, for any car: modelled where they stand at rest, in the pieces the game moves for itself."""
import math
import numpy as np
from shop import Shop, unit; PI = math.pi
def brake(car, i, hub, r=.142, caliper='red', pots=2):
    """A vented disc on its bell, which turns with the wheel, and the caliper that grips it, which does not. hub: centre of the wheel's mounting face."""
    x, y, z = hub; o = 1 if x > 0 else -1; s = Shop(car, f'wheel{i}'); d = (o, 0, 0); at = lambda k: (x - o * k, y, z)
    for a, b in ((.052, .044), (.036, .028)): s.lathe([(r * .56, -b), (r - .001, -b), (r, -b - .001), (r, -a + .001), (r - .001, -a), (r * .56, -a)][::-1], 'disc', (x, y, z), d, 56)
    for k in range(30): t = k / 30 * 2 * PI; s.box((.009, r * .36, .0035), (x - o * .040, y + math.cos(t) * r * .78, z + math.sin(t) * r * .78), 'cast', np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]), bevel=.0006, seg=1)
    s.lathe([(r * .60, -.036), (r * .60, -.030), (r * .50, -.028), (r * .50, -.004), (r * .46, 0), (0, 0)], 'cast', (x, y, z), d, 40); s = Shop(car, f'caliper{i}'); back = -1 if i < 2 else 1 # behind the axle in front, ahead of it at the back
    n, w = 9, .62; P = []
    for lo, hi, a, b in ((.60, 1.07, .058, .086), (.60, 1.07, .004, .022), (.98, 1.07, .020, .060)): # inner half, outer half, bridge
        for k in range(n):
            t0, t1 = (PI / 2 * back - w + 2 * w * (k + j) / n for j in (0, 1)); q = [(rr * r * math.cos(t), rr * r * math.sin(t)) for rr, t in ((lo, t0), (hi, t0), (hi, t1), (lo, t1))]
            v = [(x - o * e, y + c, z + f) for e in (a, b) for c, f in q]; F = [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (3, 7, 4, 0)] + ([(0, 4, 5, 1)] if k == 0 else []) + ([(2, 6, 7, 3)] if k == n - 1 else []); s.mesh(v, F if o < 0 else [f[::-1] for f in F], caliper, 40)
    for k in range(pots): t = PI / 2 * back + (k - (pots - 1) / 2) * .50; s.lathe([(0, 0), (.019, 0), (.019, .007), (.015, .010), (0, .010)], caliper, (x - o * .086, y + math.cos(t) * r * .82, z + math.sin(t) * r * .82), (-o, 0, 0), 24)
    s.lathe([(.034, 0), (.034, .050), (.050, .056), (.050, .066)][::-1], 'cast', at(.078), (-o, 0, 0), 28)
def struts(car, corners, spring='yellow', damper='blue', shaft=(True, True)):
    """MacPherson struts all round. corners: for each wheel its hub, the arm's bush on the body, the ball joint, the top of the strut. shaft: which axles are driven."""
    links = []
    for i, q in enumerate(corners):
        hub, inn, ball, top = (np.array(q[k], float) for k in ('hub', 'inn', 'ball', 'top')); x = 1 if hub[0] > 0 else -1; z = hub[2]; s = Shop(car, f'arm{i}'); fore = 1 if i < 2 else -1
        for g in (-1, 1): e = inn + (0, 0, g * .135); s.tube([e, e * .45 + ball * .55 + (0, -.004, g * .010), ball], [.0165, .0185, .017], 'black', 14); s.lathe([(.022, -.026), (.026, -.022), (.026, .022), (.022, .026)], 'rubber', e, (0, 0, 1), 20)
        s.lathe([(0, -.020), (.018, -.018), (.022, -.008), (.022, .006), (.013, .020), (.008, .028)], 'zinc', ball, seg=20); t = np.array([hub[0] - x * .095, ball[1] + .055, z - .115 * fore]); s.rod((inn[0], ball[1] + .055, t[2]), t, .0085, 'zinc', 12); s.lathe([(0, -.012), (.013, -.010), (.013, .008), (.007, .016)], 'zinc', t, seg=16)
        if shaft[i // 2]: s.tube([(x * .15, hub[1] - .004, z), (x * .35, hub[1] - .002, z), hub - (x * .085, 0, 0)], .0135, 'iron', 16, 4); [s.tube([(x * a, hub[1], z), (x * (a + c * .05), hub[1], z), (x * (a + c * .09), hub[1], z)], [.044, .036, .021], 'rubber', 20, 4, wave=.12, pitch=.015) for a, c in ((.17, 1), (abs(hub[0]) - .10, -1))]
        foot = np.array([hub[0] - x * .118, ball[1] + .055, z]); d = unit(top - foot); far = float(np.linalg.norm(top - foot)); s = Shop(car, f'strut{i}'); s.rod(foot + d * .02, foot + d * far * .56, .0265, damper, 24); s.lathe([(.027, -.010), (.030, -.008), (.030, .004), (.027, .006)], 'zinc', foot + d * far * .56, d, 24); s.lathe([(.030, -.004), (.066, .002), (.072, .012), (.068, .013), (.030, .006)], 'zinc', foot + d * far * .36, d, 32); s.box((.050, .11, .062), foot + (x * .016, .035, 0), 'cast', bevel=.010, seg=3); s.lathe([(.034, 0), (.034, .050), (.047, .055), (.047, .062)], 'cast', hub - (x * .125, 0, 0), (x, 0, 0), 26); s.tube([foot + d * far * .3 + (0, 0, .026), foot + d * far * .22 + (x * .03, 0, .06), hub + (-x * .07, .02, .075)], .0045, 'hose', 8)
        lo, hi = foot + d * (far * .36 + .014), top - d * .030; links.append(dict(inn=inn, ball=ball, foot=foot, top=top, lo=lo, hi=hi, bones=[f'arm{i}', f'strut{i}', f'spring{i}'])); s = Shop(car, f'spring{i}'); s.rod(foot + d * far * .55, top - d * .004, .0105, 'chrome', 14); s.spring(lo, hi, .058, .0062, 6.5, spring, 10); s.lathe([(.016, -.050), (.021, -.040), (.018, -.030), (.022, -.020), (.019, -.010), (.023, 0)], 'yellow', hi, d, 18); s = Shop(car); s.lathe([(.030, 0), (.066, -.002), (.072, .006), (.066, .010), (0, .012)], 'black', hi, d, 32)
    return [{k: v if k == 'bones' else np.round(v, 4).tolist() for k, v in q.items()} for q in links]
