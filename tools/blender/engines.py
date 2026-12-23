"""Engines, built up from their castings. Each is made round its own crankshaft: the crank runs along z, x to the car's left, y up, and the middle of the cylinder block is at 0."""
import math
import numpy as np
from shop import Shop, turn, orient, unit; PI = math.pi
def straight_six(s, coil):
    """The 3.1 litre L-series six of the 240Z: iron block, aluminium head with both manifolds on the left, three twin-choke 45 mm carburettors, six-branch exhaust. Cylinders 96.5 mm apart, 86 mm bores. coil: where the ignition coil's tower is."""
    B = .0965; cyl = [(2.5 - i) * B for i in range(6)]; L = .625; deck, top = .218, .322; lean = turn('Z', 4)
    with s.at((0, 0, 0), lean):
        # block: skirt, crankcase bulge, water jacket with its core plugs, webs between the cylinders
        s.prism([(-.118, -.052), (.118, -.052), (.122, -.02), (.112, .045), (.086, .088), (.084, deck), (-.084, deck), (-.086, .088), (-.112, .045), (-.122, -.02)], L, 'block', bevel=.006)
        for x in (-1, 1):
            for i in range(5): s.lathe([(0, .0), (.0165, 0), (.019, .003), (.0205, .003), (.0205, -.004)][::-1], 'zinc', (x * .0835, .155, cyl[i] - B / 2), (x, 0, 0), 24)
            for i in range(7): s.box((.012, .115, .010), (x * .087, .150, (3 - i) * B), 'block', bevel=.004)
            s.box((.010, .012, L - .02), (x * .0885, .202, 0), 'block', bevel=.004); s.box((.012, .014, L - .02), (x * .118, -.046, 0), 'block', bevel=.003)
        # sump: pressed steel, deep at the back, with its row of small bolts
        s.box((.236, .010, L), (0, -.058, 0), 'black', bevel=.003); s.box((.200, .045, L * .96), (0, -.082, 0), 'black', bevel=.016, seg=3); s.box((.205, .085, .30), (0, -.112, -.14), 'black', bevel=.022, seg=4, taper=(1.05, 1.08))
        for i in range(9): [s.bolt((x * .110, -.064, (i - 4) * .073), (0, -1, 0), .009) for x in (-1, 1)]
        s.bolt((.02, -.156, -.16), (0, -1, 0), .019)
        # head, gasket and cam cover
        s.box((.172, .0025, L), (0, deck + .001, 0), 'mesh', bevel=.0004, seg=1); s.prism([(-.084, deck + .003), (.084, deck + .003), (.090, deck + .020), (.090, top - .012), (.080, top), (-.076, top), (-.080, top - .03), (-.066, deck + .055), (-.084, deck + .022)], L, 'alloy', bevel=.004)
        c = top + .004; s.box((.158, .008, L - .006), (.002, c, 0), 'alloy', bevel=.0025); s.prism([(-.071, c), (.075, c), (.073, c + .046), (.058, c + .072), (.030, c + .080), (-.026, c + .080), (-.054, c + .072), (-.069, c + .046)], L - .03, 'alloy', bevel=.008, seg=4)
        for i in range(7): s.box((.0042, .0075, L - .085), (-.036 + i * .0125, c + .081, -.012), 'alloy', bevel=.0014)  # polished ribs along the cover, with the valleys painted
        s.box((.082, .0016, L - .080), (.0015, c + .0795, -.012), 'black', bevel=.0005, seg=1)
        for i in range(5): [s.bolt((.002 + x * .0735, c + .004, (i - 2) * .143), a=.010) for x in (-1, 1)]
        s.lathe([(.024, 0), (.024, .012), (.031, .014), (.033, .017), (.033, .026), (.030, .030), (.008, .031), (0, .031)], 'black', (.004, c + .076, L / 2 - .055), seg=32); [s.box((.062, .006, .008), (.004, c + .108, L / 2 - .055), 'black', turn('Y', a), .002) for a in (20,)]
        s.lathe([(.011, 0), (.011, .018), (.009, .020)], 'zinc', (.052, c + .070, -L / 2 + .09), (.6, 1, 0)); s.hose([(.060, c + .083, -L / 2 + .09), (.095, c + .105, -L / 2 + .06), (.135, c + .07, -L / 2 + .02), (.13, c - .03, -L / 2 - .01)], .0105)
        # spark plugs, their caps and leads on the right
        for i, z in enumerate(cyl): s.lathe([(.0095, -.012), (.0095, .006), (.0075, .008), (.0072, .020), (.0088, .022), (.0082, .050), (.0065, .056), (0, .056)], 'black', (-.080, deck + .046, z), (-1, .42, 0), 16)
        d = np.array([-.108, .115, L / 2 - .075]); up = unit((-.45, 1, .12)); O = orient(up); s.lathe([(.014, -.075), (.014, -.02), (.026, -.012), (.033, 0), (.033, .034), (.036, .036), (.036, .042)], 'alloy', d, up, 28); s.lathe([(.0365, .042), (.0365, .062), (.031, .072), (.024, .078), (0, .078)], 'soot', d, up, 28)
        for i in range(7):
            a = i / 6 * 2 * PI + .3; o = np.array([0, .070, 0]) if i == 6 else np.array([math.cos(a) * .024, .068, math.sin(a) * .024]); q = d + O @ o; s.lathe([(.0072, 0), (.0072, .016), (.0052, .020), (0, .020)], 'soot', q, up, 14); e = q + up * .018
            if i < 6: z = cyl[i]; t = np.array([-.080, deck + .046, z]) + unit((-1, .42, 0)) * .052; s.tube([e, e + up * .035 + (0, 0, -.01), ((e + t) / 2) + (-.022, .055 + .006 * i, 0), t + (-.030, .030, .012), t], .0038, 'red', 8, 7)
            else: c1 = turn('Z', -4) @ coil; s.tube([e, e + up * .05, (e + c1) / 2 + (0, .085, .03), c1 + (.035, .045, .050), c1 + (0, 0, .012), c1 - (0, 0, .004)], .0038, 'red', 8, 8)
        for i in range(3): s.box((.006, .010, .046), (-.092, deck + .098, (1 - i) * .19 - .02), 'black', bevel=.002) # combs that hold the leads apart
        # right-hand side: oil filter, starter, dipstick, engine mount
        s.lathe([(.030, 0), (.047, .003), (.0475, .010), (.0475, .080), (.042, .090), (.020, .092), (0, .092)], 'white', (-.115, .032, .10), (-1, -.12, 0), 32); s.lathe([(.0478, .012), (.0478, .030)], 'blue', (-.115, .032, .10), (-1, -.12, 0), 32)
        s.rod((-.150, -.005, -.335), (-.150, -.005, -.17), .037, 'black', 24); s.rod((-.128, .055, -.325), (-.128, .055, -.225), .021, 'zinc', 20); s.lathe([(.030, 0), (.043, .012), (.043, .05)], 'alloy', (-.150, -.005, -.385), (0, 0, 1)); s.bolt((-.128, .055, -.225), (0, 0, 1), .012, 'brass')
        s.tube([(-.112, -.01, -.02), (-.128, .10, -.02), (-.122, .24, -.03), (-.118, .30, -.03)], .0045, 'zinc', 8); s.lathe([(.011, 0), (.011, .003), (.009, .004), (0, .004)], 'yellow', (-.118, .305, -.030), (0, .2, 1), 16)
        for x in (-1, 1): s.box((.055, .012, .085), (x * .142, .028, .04), 'black', turn('Z', -x * 18), .003); s.lathe([(.034, 0), (.036, .004), (.031, .018), (.031, .024), (.036, .036), (.034, .040)], 'rubber', (x * .180, -.022, .04), (x * .45, 1, 0), 26); s.bolt((x * .178, .036, .04), (x * .45, 1, 0), .017)
        # front: timing cover, water pump, pulleys, fan
        z = L / 2; s.prism([(-.095, -.05), (.095, -.05), (.090, .06), (.076, .20), (.076, .30), (-.070, .30), (-.074, .20), (-.090, .06)], .030, 'alloy', (0, 0, z + .014), bevel=.006); [s.bolt((x, y, z + .029), (0, 0, 1), .011) for x, y in ((-.082, -.03), (.082, -.03), (-.078, .06), (.078, .06), (-.066, .15), (.066, .15), (-.062, .27), (.064, .27))]
        s.lathe([(.055, 0), (.052, .016), (.040, .026), (.026, .030), (.026, .052), (0, .052)], 'alloy', (.0, .150, z + .028), (0, 0, 1)); s.lathe([(0, 0), (.030, 0), (.074, .002), (.077, .004), (.077, .014), (.074, .016), (.072, .016), (.072, .022), (.077, .024), (.077, .036), (.074, .038), (.030, .036), (.028, .046), (0, .046)], 'black', (0, 0, z + .030), (0, 0, 1), 40); s.bolt((0, 0, z + .076), (0, 0, 1), .027)
        s.pulley((0, .150, z + .085), .062, .020, 'black'); s.alternator((-.165, .085, z - .020), .062, .105); s.box((.075, .010, .022), (-.115, .150, z + .035), 'zinc', turn('Z', 28), .003); s.bolt((-.148, .134, z + .047), (0, 0, 1), .012)
        s.belt([(0, 0, .072), (0, .150, .060), (-.165, .085, .036)], .012, z + .062)
        with s.at((0, .150, z + .112)): # the fan: five blades, twisted and curled
            s.lathe([(0, -.012), (.045, -.012), (.047, -.008), (.047, .012), (.040, .016), (0, .016)], 'black', d=(0, 0, 1), seg=32); [s.bolt((math.cos(a) * .028, math.sin(a) * .028, .016), (0, 0, 1), .010) for a in (0, PI / 2, PI, -PI / 2)]
            for k in range(7):
                R = turn('Z', k * 360 / 7 + 9 * (k % 2)); w = lambda u, v: (.040 + u * .135, (v - .5) * (.050 + .030 * u), .006 + (v - .5) * -(.032 - .008 * u) + .010 * math.sin(PI * v))
                with s.at((0, 0, 0), R): s.sheet(w, 8, 6, 'black'); s.sheet(lambda u, v: np.array(w(u, 1 - v)) - (0, 0, .0025), 8, 6, 'black')
        # thermostat housing and the stub of the top hose
        s.lathe([(.034, 0), (.034, .012), (.029, .016), (.029, .038), (.022, .048), (0, .050)], 'alloy', (.022, top - .004, z + .030), (0, .5, 1)); [s.bolt((.022 + x * .034, top + .008, z + .040), (0, .5, 1), .011) for x in (-1, 1)]
        # gearbox: bell housing, ribs, body
        s.lathe([(.175, 0), (.178, .006), (.172, .014), (.158, .05), (.128, .125), (.100, .160), (.094, .165)], 'alloy', (0, .035, -z + .004), (0, 0, -1), 40); s.box((.170, .175, .26), (0, .020, -z - .28), 'alloy', bevel=.030, seg=4); [s.box((.188, .010, .010), (0, .02 + y, -z - .28), 'alloy', bevel=.003) for y in (-.04, .04)]
        [s.bolt((math.cos(a) * .166, .035 + math.sin(a) * .166, -z - .010), (0, 0, -1), .013) for a in np.linspace(.3, PI - .3, 6)]
        # inlet: six runners from head to carburettors, a balance pipe, the carburettors with their fuel rail and linkage
        yc = .285
        for i, zz in enumerate(cyl): s.tube([(.086, .268, zz), (.112, .272, zz), (.146, yc, zz)], [.026, .0245, .0235], 'alloy', 20, 6, False)
        s.box((.010, .062, L - .055), (.092, .268, 0), 'alloy', bevel=.003); s.rod((.122, .246, cyl[0]), (.122, .246, cyl[5]), .0095, 'alloy')
        for i in range(3):
            zc = (cyl[i * 2] + cyl[i * 2 + 1]) / 2
            for a in range(2): s.lathe([(.0245, 0), (.036, .001), (.036, .009), (.0245, .010)], 'alloy', (.140, yc, cyl[i * 2 + a]), (1, 0, 0), 24)
            s.box((.0055, .056, .165), (.1535, yc, zc), 'rubber', bevel=.001); s.box((.007, .060, .170), (.1455, yc, zc), 'alloy', bevel=.002); s.weber((.156, yc, zc), B, .070)
            for e in (-1, 1): s.lathe([(.006, 0), (.0075, .004), (.0075, .010), (.006, .014)], 'zinc', (.224 + .004, yc + .052, zc - .012 + e * .008), (0, 0, e), 14)
            q = (.236, yc + .058, zc - .012); s.tube([q, (.262, yc + .060, zc - .012), (.272, yc + .066, zc - .012)], .0062, 'zinc', 10)
        s.tube([(.274, yc + .067, cyl[0] + .03), (.274, yc + .067, 0), (.274, yc + .067, cyl[5] - .02), (.25, yc + .05, cyl[5] - .08), (.18, yc - .02, cyl[5] - .13)], .0075, 'mesh', 12, 8); [s.lathe([(.0095, -.009), (.0105, -.006), (.0105, .006), (.0095, .009)], 'red', (.274, yc + .067, zz), (0, 0, 1), 6, 20.) for zz in (cyl[0] + .025, cyl[1] - .05, cyl[3] - .05, cyl[5] + .02)]
        s.rod((.128, yc + .088, cyl[0]), (.128, yc + .088, cyl[5]), .0042, 'zinc', 10); [s.box((.026, .030, .004), (.112, yc + .078, zz), 'zinc', bevel=.0015) for zz in (cyl[0] - .02, cyl[3] + .02, cyl[5] + .02)]
        for i in range(3): zc = (cyl[i * 2] + cyl[i * 2 + 1]) / 2 + B / 2 + .030; s.rod((.128, yc + .088, zc), (.174, yc + .004, zc), .0028, 'zinc', 8); s.lathe([(.0052, -.004), (.0062, 0), (.0052, .004)], 'zinc', (.128, yc + .088, zc), (0, 0, 1), 12); s.lathe([(.0052, -.004), (.0062, 0), (.0052, .004)], 'zinc', (.174, yc + .004, zc), (0, 0, 1), 12)
        # exhaust: six long branches, three into one and three into one, that turn down and back
        s.box((.009, .046, L - .06), (.0915, .232, 0), 'iron', bevel=.002)
        for i, zz in enumerate(cyl):
            g = i // 3; j = i % 3; end = np.array([.150 + (.021 if j == 1 else 0), -.085 + (.036 if j == 1 else 0), -.215 - g * .055]) + (0, 0, (j - 1) * .021); s.box((.008, .048, .062), (.099, .228, zz), 'iron', bevel=.002); [s.bolt((.103, .228 + a * .017, zz + a * .023), (1, 0, 0), .011, 'brass') for a in (-1, 1)]
            s.tube([(.098, .228, zz), (.135, .222, zz - .004), (.170, .185, zz - .03), (.176, .10, (zz * .55 + end[2] * .45)), (.165, .0, end[2] + .055), end], .0195, 'iron', 16, 9, False)
        for g in range(2): e = np.array([.158, -.075, -.225 - g * .055]); s.tube([e + (0, .012, .02), e + (-.002, -.030, -.04), (.135, -.105 - g * .012, -.36 - g * .02), (.105 - g * .05, -.115, -.55), (.105 - g * .05, -.115, -.72)], [.034, .031, .025, .024, .024], 'iron', 20, 8)
        s.tube([(-.10, .29, -.29), (-.105, .30, -.10), (-.100, .297, .12), (-.085, .29, .26)], .0062, 'black', 8); [s.tube([(-.100, .297, zz), (-.115, .25, zz + .01), (-.10, .17, zz + .015)], .0032, 'black', 6) for zz in (-.20, .02, .2)]
    return dict(top=top + .11, front=L / 2 + .13)
def turbo_four(s):
    """The Integrale's two-litre sixteen-valve: iron block, aluminium head with a cam cover over each shaft, toothed belt at the front end, exhaust and turbocharger on +x, inlet chamber on -x. Cylinders 91 mm apart, 84 mm bores."""
    B = .091; cyl = [(1.5 - i) * B for i in range(4)]; L = .415; deck, top = .228, .345; z = L / 2
    # block: skirt, water jacket, webs, core plugs; sump with its fins
    s.prism([(-.120, -.055), (.120, -.055), (.124, -.02), (.110, .050), (.088, .092), (.086, deck), (-.086, deck), (-.088, .092), (-.110, .050), (-.124, -.02)], L, 'block', bevel=.006)
    for x in (-1, 1):
        for i in range(3): s.lathe([(.0205, -.004), (.0205, .003), (.019, .003), (.0165, 0), (0, 0)], 'zinc', (x * .0855, .160, cyl[i] - B / 2), (x, 0, 0), 24)
        for i in range(5): s.box((.013, .118, .010), (x * .089, .155, (2 - i) * B), 'block', bevel=.004)
        s.box((.011, .013, L - .02), (x * .0905, .210, 0), 'block', bevel=.004)
    s.box((.240, .012, L), (0, -.061, 0), 'alloy', bevel=.003); s.box((.212, .095, L * .94), (0, -.112, 0), 'alloy', bevel=.018, seg=3, taper=(1.06, 1.03)); [s.box((.222, .060, .004), (0, -.125, (i - 5) * .034), 'alloy', bevel=.0015, seg=1) for i in range(11)]; s.bolt((.04, -.160, -.10), (0, -1, 0), .019)
    # head: gasket, casting, two cam covers with the plug valley between them
    s.box((.176, .0025, L), (0, deck + .001, 0), 'mesh', bevel=.0004, seg=1); s.prism([(-.090, deck + .003), (.090, deck + .003), (.104, deck + .030), (.106, top), (-.106, top), (-.104, deck + .030)], L, 'alloy', bevel=.005)
    for x in (-1, 1):
        s.prism([(x * .062 - .042, top), (x * .062 + .042, top), (x * .062 + .040, top + .034), (x * .062 + .026, top + .052), (x * .062 - .026, top + .052), (x * .062 - .040, top + .034)][::1], L - .012, 'red', bevel=.007, seg=4); [s.box((.0045, .0055, L - .070), (x * .062 + (i - 2) * .0095, top + .0535, 0), 'alloy', bevel=.0014) for i in range(5)]
        [s.bolt((x * .062 + e * .0385, top + .036, (i - 1.5) * .118), (e * .5, 1, 0), .009) for e in (-1, 1) for i in range(4)]
    s.box((.034, .010, L - .05), (0, top + .020, 0), 'black', bevel=.003); s.lathe([(.022, 0), (.022, .010), (.029, .012), (.031, .016), (.031, .026), (.027, .030), (0, .030)], 'black', (-.062, top + .056, -z + .075), seg=30); s.box((.050, .006, .008), (-.062, top + .087, -z + .075), 'black', turn('Y', 35), .002)
    d = np.array([.062, top + .020, -z - .012]); s.lathe([(.030, 0), (.030, .022), (.034, .024), (.034, .044), (.030, .060), (0, .062)], 'black', d, (0, 0, -1), 28) # distributor on the end of the exhaust cam
    for i, zz in enumerate(cyl): s.lathe([(.0125, 0), (.0125, .012), (.0085, .016), (.0085, .028), (0, .030)], 'soot', (0, top + .022, zz), seg=16); a = i * PI / 2 + .6; e = d + (math.cos(a) * .018, math.sin(a) * .018, -.058); s.tube([(0, top + .048, zz), (.004 * i, top + .064, zz - .02), (.012 + .004 * i, top + .070, -z + .05), (.030 + .006 * i, top + .074, -z - .03), e + (0, .010, -.028), e], .0037, 'black', 8, 8)
    # front end: the belt's cover in two halves, crank pulley, alternator, water pump, ribbed belt
    s.prism([(-.075, -.045), (.075, -.045), (.082, .06), (.072, .18), (.112, .30), (.112, top + .040), (.090, top + .062), (-.090, top + .062), (-.112, top + .040), (-.112, .30), (-.072, .18), (-.082, .06)], .050, 'black', (0, 0, z + .027), bevel=.010, seg=3); s.prism([(-.090, .30), (.090, .30), (.094, top + .030), (-.094, top + .030)], .004, 'black', (0, 0, z + .053), bevel=.002); [s.bolt((x, y, z + .052), (0, 0, 1), .010) for x, y in ((-.060, -.02), (.060, -.02), (-.060, .10), (.060, .10), (-.096, .32), (.096, .32), (0, top + .045))]
    s.lathe([(0, 0), (.028, 0), (.066, .002), (.068, .004), (.068, .030), (.066, .032), (.026, .030), (.024, .040), (0, .040)], 'black', (0, 0, z + .054), (0, 0, 1), 40); s.bolt((0, 0, z + .094), (0, 0, 1), .026); s.alternator((-.175, .050, z - .015), .062, .110); s.box((.080, .012, .024), (-.120, .118, z - .010), 'zinc', turn('Z', 25), .003); s.pulley((-.020, .118, z + .068), .048, .022, 'zinc'); s.belt([(0, 0, .068), (-.020, .118, .048), (-.175, .050, .036)], .014, z + .068)
    # inlet, on the back: four runners up into a cast chamber, injectors in their rail, throttle body
    for i, zz in enumerate(cyl): s.tube([(-.104, .292, zz), (-.135, .300, zz), (-.168, .335, zz), (-.176, .385, zz)], [.024, .023, .022, .023], 'alloy', 18, 7, False); s.lathe([(.0075, 0), (.0075, .024), (.010, .026), (.010, .044), (.006, .048), (0, .048)], 'black', (-.120, .318, zz), (-.35, 1, 0), 14); s.box((.016, .012, .020), (-.146, .356, zz), 'white', turn('Z', 20), .002)
    s.rod((-.140, .372, cyl[0] + .04), (-.140, .372, cyl[3] - .04), .0085, 'zinc', 14); s.box((.010, .058, L - .03), (-.108, .290, 0), 'alloy', bevel=.003); s.prism([(-.215, .375), (-.140, .375), (-.128, .400), (-.134, .432), (-.158, .448), (-.200, .446), (-.224, .428), (-.228, .398)], L - .03, 'cast', bevel=.010, seg=4); [s.box((.070, .004, .006), (-.178, .449, (i - 2) * .070), 'alloy', bevel=.0015) for i in range(5)]
    s.lathe([(.040, 0), (.040, .010), (.032, .014), (.032, .055), (.037, .058), (.037, .066), (0, .066)], 'alloy', (-.178, .412, -z + .014), (0, 0, -1), 30); s.box((.022, .030, .026), (-.224, .412, -z - .026), 'black', bevel=.004)
    # exhaust, facing forwards: a cast manifold into the turbocharger, its heat shield, the pipe down
    T = np.array([.235, .165, -.030]); s.box((.010, .056, L - .04), (.110, .288, 0), 'iron', bevel=.003); [s.tube([(.108, .288, zz), (.150, .280, zz * .94), (.188, .250, zz * .55 - .012), T + (-.012, .056, 0)], [.021, .021, .022, .025], 'iron', 16, 7, False) for zz in cyl]; [s.bolt((.116, .288 + a * .022, zz + a * .030), (1, 0, 0), .011, 'brass') for zz in cyl for a in (-1, 1)]
    s.box((.062, .012, .062), T + (-.012, .058, 0), 'iron', bevel=.004)
    def scroll(c, way, R, m): # a snail shell: the pipe round the wheel grows as it winds, then leaves it straight
        a = np.linspace(0, 2 * PI * .97, 26); r = np.linspace(.010, .027, 26); P = [c + (math.cos(t) * (R + q * .55), math.sin(t) * (R + q * .55), 0) for t, q in zip(a, r)]; s.tube(P + [P[-1] + way * .035, P[-1] + way * .075], np.append(r, [.027, .026]), m, 16, 60); s.lathe([(0, -.012), (R * .95, -.012), (R * 1.05, 0), (R * .95, .012), (0, .012)], m, c, (0, 0, 1), 30); return P[-1] + way * .075
    cold = T + (0, 0, .062); out = scroll(cold, np.array([0., 1., 0.]), .040, 'alloy'); scroll(T - (0, 0, .052), np.array([0., 1., 0.]), .038, 'iron'); s.rod(T - (0, 0, .045), T + (0, 0, .055), .026, 'iron', 24); s.lathe([(.029, .010), (.029, .046), (.033, .049), (.033, .058)], 'alloy', cold, (0, 0, 1), 26); s.lathe([(.036, .008), (.036, .030), (.044, .034), (.044, .044)], 'iron', T - (0, 0, .052), (0, 0, -1), 26)
    s.tube([T - (0, 0, .095), T + (.004, -.010, -.135), T + (-.015, -.075, -.158), T + (-.080, -.220, -.150), T + (-.180, -.330, -.120), T + (-.300, -.345, -.110)], .030, 'iron', 18, 9); s.lathe([(0, 0), (.026, .002), (.030, .010), (.030, .030), (.026, .038), (.008, .040), (0, .040)], 'zinc', T + (.052, .062, .020), (0, 1, 0), 24); s.rod(T + (.052, .062, .020), T + (.046, -.02, -.075), .0032, 'zinc', 8); s.tube([T + (0, .026, .004), T + (-.02, .075, .035), (.150, .20, .06), (.118, .13, .07)], .0055, 'mesh', 10)
    # gearbox and front differential, on the far end
    s.lathe([(.170, 0), (.173, .006), (.166, .014), (.150, .060), (.135, .080)], 'alloy', (0, .010, -z + .002), (0, 0, -1), 40); s.box((.215, .200, .21), (-.010, -.005, -z - .175), 'alloy', bevel=.036, seg=4); s.box((.180, .150, .020), (-.010, -.005, -z - .290), 'alloy', bevel=.008); [s.box((.225, .008, .009), (-.010, y, -z - .175), 'alloy', bevel=.002) for y in (-.065, -.02, .03)]; [s.box((.008, .208, .009), (x, -.005, -z - .175), 'alloy', bevel=.002) for x in (-.07, .05)]
    s.lathe([(.085, -.075), (.092, -.060), (.092, .060), (.085, .075)], 'alloy', (-.150, -.070, -z - .150), (0, 0, 1), 32); [s.bolt((math.cos(a) * .160, .010 + math.sin(a) * .160, -z - .010), (0, 0, -1), .013) for a in np.linspace(.2, PI - .2, 6)]; s.rod((-.120, .115, -z - .12), (-.120, .115, -z + .10), .036, 'black', 24); s.rod((-.080, .150, -z - .10), (-.080, .150, -z + .01), .019, 'zinc', 18)
    s.lathe([(.032, 0), (.046, .003), (.0465, .010), (.0465, .078), (.040, .088), (0, .090)], 'white', (.118, .005, .115), (1, -.25, 0), 30); s.lathe([(.0468, .012), (.0468, .028)], 'red', (.118, .005, .115), (1, -.25, 0), 30)
    return dict(out=out, cold=cold + (0, 0, .058), throttle=np.array([-.178, .412, -z - .052]), water=np.array([.03, .30, -z - .02]))
