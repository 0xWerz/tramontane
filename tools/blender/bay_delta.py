"""What sits under the Lancia's bonnet: the engine across the car, cooling in front of it, sheet metal round it."""
import math
import numpy as np
from shop import Shop, turn; from engines import turbo_four; PI = math.pi
FW, WZ = .905, 1.24; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - a) / (b - a))))
def bay(car, skin):
    """skin(x, z): how high the outside of the car is above that spot."""
    s = Shop(car); O = np.array([-.115, .315, 1.335]); R = turn('X', 15) @ turn('Y', -90); W = lambda p: O + R @ np.asarray(p, float) # the belt end is on the car's right, the head leans forward
    with s.at(O, R, bone='engine'): e = turbo_four(s)
    lid = lambda x, z: skin(x, z) - .018
    # ---- inner wings: rail, wall and the ledge the wing bolts to, swelling round the strut tower
    ROW = np.concatenate([np.linspace(.24, .70, 24), [.715, .73, .75, .78]]); n = len(ROW) - 1
    def out(y, z): w = .470 + .115 * sm(.46, .72, y); d = abs(z - WZ); return (min(w, w + (.545 - math.sqrt(.118 ** 2 - d * d) * .85 - w) * sm(.30, .42, y)) if d < .118 else w) - .008 * math.exp(-((y - .50) / .012) ** 2)
    for x in (1, -1):
        flip = (lambda f: f) if x < 0 else (lambda f: lambda u, v: f(1 - u, v)); top = lambda z: min(.80, lid(x * .60, z)); at = lambda u: FW + u * (1.80 - FW)
        s.sheet(flip(lambda u, v: (lambda j, z: (x * out(ROW[j], z), min(ROW[j], top(z) - (n - j) * .0004), z))(round(v * n), at(u))), 80, n, 'paint', 30); s.sheet(flip(lambda u, v: (x * (out(.78, at(u)) + v * .055), top(at(u)) + .001, at(u))), 80, 2, 'paint'); [s.bolt((x * (out(.78, at(u)) + .030), top(at(u)) + .001, at(u)), a=.009, m='black', head=.5) for u in (.08, .3, .55, .8)]
        s.lathe([(.112, -.030), (.110, -.006), (.102, 0), (0, 0)], 'paint', (x * .545, .752, WZ), seg=44); s.strut_top((x * .545, .752, WZ)); s.box((.065, .090, .94), (x * .430, .205, 1.36), 'under', bevel=.008)
    s.tube([(.545, .790, WZ), (.40, .806, WZ - .02), (0, .812, WZ - .035), (-.40, .806, WZ - .02), (-.545, .790, WZ)], .0145, 'zinc', 18, 6); [s.box((.10, .006, .075), (x * .545, .785, WZ), 'zinc', bevel=.002) for x in (1, -1)] # strut brace
    # ---- bulkhead
    s.sheet(lambda u, v: (lambda x, y: (x, y, FW + .006 * sum(math.exp(-((x - c) / .010) ** 2) for c in (-.44, -.30, .30, .44)) * sm(.32, .36, y) * sm(.66, .62, y) - sm(.20, .12, abs(x)) * sm(.46, .34, y) * .10))(-.60 + 1.2 * u, .17 + v * .66), 100, 36, 'paint', 30); s.box((1.14, .010, .014), (0, .835, FW + .002), 'rubber', bevel=.004)
    q = np.array([.36, .640, FW + .010]); s.lathe([(.055, 0), (.098, .004), (.114, .020), (.118, .040), (.118, .046), (.106, .078), (.086, .098), (0, .106)], 'black', q, (0, 0, 1), 44); s.rod(q + (0, 0, .10), q + (0, 0, .225), .0165, 'cast', 20); s.box((.055, .050, .120), q + (0, .052, .160), 'bottle', bevel=.010, seg=3); s.lathe([(.022, 0), (.022, .015), (0, .017)], 'yellow', q + (0, .077, .160), seg=24)
    # ---- cooling: radiator on the right, intercooler on the left, fans, pipes
    RZ = 1.715; s.radiator(.46, .32, .042, (-.13, .455, RZ), top=.036); s.box((.21, .32, .050), (.235, .455, RZ), 'alloy', bevel=.004); [s.box((.200, .0022, .056), (.235, .315 + i * .0125, RZ), 'mesh', bevel=.0006, seg=1) for i in range(23)]; [s.box((.225, .040, .062), (.235, .455 + k * .172, RZ), 'alloy', bevel=.012, seg=3) for k in (1, -1)]
    s.lathe([(.148, 0), (.152, .004), (.152, .030), (.146, .030)], 'black', (-.13, .455, RZ - .062), (0, 0, 1), 44); s.rod((-.13, .455, RZ - .085), (-.13, .455, RZ - .030), .036, 'black', 26); [s.box((.030, .120, .003), (-.13 + math.sin(a) * .085, .455 + math.cos(a) * .085, RZ - .045), 'black', turn('Z', -math.degrees(a)) @ turn('Y', 24), .001) for a in np.arange(6) * PI / 3]; [s.box((.012, .11, .004), (-.13 + math.sin(a) * .093, .455 + math.cos(a) * .093, RZ - .064), 'black', turn('Z', -math.degrees(a)), .001) for a in np.arange(3) * 2 * PI / 3 + .4]
    s.hose([W(e['out']), W(e['out']) + (.01, .06, .01), (.05, .690, 1.60), (.17, .690, 1.665), (.235, .665, RZ - .005)], .0255); s.hose([(.300, .285, RZ - .02), (.385, .300, 1.64), (.420, .420, 1.52), (.405, .600, 1.36), (.360, .735, 1.22), W(e['throttle']) + (.06, .01, 0), W(e['throttle'])], .0285, n=12); s.hose([W(e['water']), W(e['water']) + (.06, .05, .02), (.18, .60, 1.58), (.02, .655, 1.66), (-.05, .650, RZ - .02)], .0165); s.hose([(-.33, .290, RZ - .03), (-.36, .270, 1.62), (-.36, .300, 1.50), W((.02, .118, .25))], .0165)
    # ---- air box, battery, bottles, looms
    s.box((.19, .15, .24), (-.440, .600, 1.600), 'black', bevel=.014, seg=3); s.box((.196, .010, .246), (-.440, .625, 1.600), 'black', bevel=.003); s.hose([(-.360, .600, 1.55), (-.30, .575, 1.53), (-.22, .50, 1.56), W(e['cold']) + (-.05, .0, .01), W(e['cold'])], .030, wave=.06, pitch=.012); s.battery((.445, .560, 1.590), (.150, .175, .225)); s.box((.19, .010, .26), (.445, .465, 1.590), 'black', bevel=.004)
    s.bottle((-.470, .690, 1.015), (.12, .14, .11)); s.box((.115, .045, .075), (.20, .790, FW + .045), 'black', bevel=.005); s.box((.05, .05, .05), (-.16, .77, FW + .035), 'black', bevel=.006)
    for x in (1, -1): s.tube([(x * .30, .800, FW + .015), (x * .50, .770, .96), (x * .555, .772, 1.08), (x * .44, .775, WZ - .02), (x * .47, .768, 1.40), (x * .555, .740, 1.52), (x * .52, .700, 1.70), (x * .52, .66, 1.79)], .0085, 'black', 10, 14)
    s.tube([(-.30, .800, FW + .015), (0, .806, FW + .02), (.30, .800, FW + .015)], .0095, 'black', 10); s.tube([W((-.140, .372, .16)), W((-.150, .392, .22)), (-.40, .72, 1.06), (-.46, .60, .97), (-.42, .40, FW + .01)], .0050, 'mesh', 8, 8)
    # ---- front panel, cross-member, rack, anti-roll bar
    s.box((1.10, .036, .034), (0, .715, 1.775), 'paint', bevel=.006); s.box((1.06, .055, .050), (0, .235, 1.760), 'under', bevel=.008); [s.box((.034, .46, .030), (x * .40, .475, 1.775), 'paint', bevel=.005) for x in (1, -1)]; [s.horn((x * .47, .40, 1.79), (0, -.1, 1)) for x in (1, -1)]; s.box((.09, .030, .035), (0, .738, 1.775), 'zinc', bevel=.004)
    s.box((.76, .060, .12), (0, .170, WZ - .04), 'black', bevel=.014, seg=3); s.rod((-.24, .240, WZ - .125), (.24, .240, WZ - .125), .0225, 'alloy', 20); [s.tube([(x * .235, .240, WZ - .125), (x * .30, .240, WZ - .125), (x * .355, .240, WZ - .125)], [.030, .026, .016], 'rubber', 18, 4, wave=.14, pitch=.014) for x in (1, -1)]
    s.tube([(.62, .20, WZ + .02), (.55, .20, WZ + .24), (.36, .165, WZ + .32), (-.36, .165, WZ + .32), (-.55, .20, WZ + .24), (-.62, .20, WZ + .02)], .0115, 'black', 12, 8)
    # ---- underneath: propeller shaft, rear differential, exhaust run
    s.tube([(-.02, .265, .98), (0, .265, .50), (0, .262, -.40), (0, .300, -1.08)], .031, 'zinc', 20, 3); s.box((.20, .17, .22), (0, .310, -WZ), 'cast', bevel=.030, seg=4); [s.box((.014, .12, .007), (x, .310, -WZ - .114), 'alloy', bevel=.003) for x in (-.05, -.017, .017, .05)]; s.box((.86, .055, .065), (0, .200, -WZ + .17), 'black', bevel=.010); s.box((.86, .055, .065), (0, .200, -WZ - .17), 'black', bevel=.010)
