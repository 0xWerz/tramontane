# The S15's wheels and tyres, front (18 x 9.5, 245/40) and rear (19 x 10.5, 285/35). Real grooves, real spokes; nothing is drawn on. usage: uv run --with numpy --with scipy --with scikit-image s15_wheel.py <prefix>, then bun tools/slim.ts <prefix>F and <prefix>R
import sys, numpy as np
sys.dont_write_bytecode = True; from forge import PI, sm, lerp, join, cut, block, solid, sheet, curve, lathe, face_out, slab, weld
LUG = .05715
class Wheel:
    """seat: radius the bead sits on; half: middle to the outer face of the flange; free, wall: radius and half width of the tyre; tread: half its flat; mount: where the hub meets it; pitch: blocks round the tyre."""
    def __init__(s, seat, half, free, wall, tread, mount, pitch): s.seat, s.half, s.free, s.wall, s.tread, s.mount, s.pitch = seat, half, free, wall, tread, mount, pitch; s.hub = mount + .040; s.end = half - .020; s.inner = seat - .0105
    def face(s, w, a, b):
        """Six broad spokes that fall from the lip to the hub, each with a pocket milled into its shoulder."""
        r = np.hypot(a, b); f = np.arctan2(a, b); step = 2 * PI / 6; f = np.abs((f + step / 2) % step - step / 2); x, t = r * np.cos(f), r * np.sin(f); u = np.clip((x - .052) / (s.inner - .052), 0, 1.1)
        top = s.hub + (s.end - s.hub) * u ** 1.55; slope = (s.end - s.hub) * 1.55 * np.maximum(u, .02) ** .55 / (s.inner - .052); k = 1 / np.sqrt(1 + slope * slope); half = .0208 - .0050 * np.sin(PI * np.clip(u * 1.3, 0, 1)) + .0125 * sm(.70, 1.04, u); deep = .0150 - .0030 * sm(.1, .7, u)
        y = (w - top) * k; spoke = block(t, y + deep, half + (y + deep) * -.10, deep, .0050); spoke = np.maximum(spoke, .028 - x)
        hub = block(r, w - (s.hub - .021), .0725, .0210, .0055); ring = block(r - (s.inner + .0050), w - (s.end - .012),   .0085, .0150, .0050); d = join(join(spoke, hub, .010), ring, .0105)
        pocket = np.maximum(np.maximum(block(t, x - lerp(.052, s.inner, .70), .0098 + .0060 * sm(.55, .9, u), .030, .0070), -(y + .0062)), y - .02); d = cut(d, pocket, .0034)   # the milled pocket
        groove = np.maximum(np.abs(t) - .0056, np.maximum(-(y + .0036), np.abs(x - lerp(.052, s.inner, .27)) - .016)); d = cut(d, groove, .0026)
        g = np.abs((np.arctan2(a, b) + PI / 5) % (2 * PI / 5) - PI / 5); q = np.hypot(r * np.cos(g) - LUG, r * np.sin(g)); d = cut(d, np.maximum(q - .0135, (s.hub - .020) - w), .0030); return cut(d, np.maximum(r - .0365, (s.hub - .030) - w), .0030)   # seats of the nuts, and the bore
    def map(s, r): return np.where(r < .2159, r + s.seat - .2159, s.seat + (r - .2159) / (.3270 - .2159) * (s.free - s.seat))
    def turned(s, OUT):
        f = s.half; lip = [(f - .0170, s.seat - .0002), (f - .0140, s.seat + .0004), (f - .0095, s.seat + .0016), (f - .0050, s.seat + .0040), (f - .0020, s.seat + .0068), (f - .0004, s.seat + .0098), (f, s.seat + .0124), (f - .0010, s.seat + .0146), (f - .0036, s.seat + .0152)]; p, n, u = lathe(curve(lip, 4), 144); OUT.append((*face_out(p, n, u, lambda p: np.stack([np.ones(len(p)) * .6, -p[:, 1] * 3, -p[:, 2] * 3], 1)), np.full(len(p) // 3, 'rim')))
        well = [(f - .0165, s.seat - .0002), (f - .036, s.seat - .0008), (f - .060, s.seat - .0040), (f - .080, s.seat - .0150), (f - .094, s.seat - .0185), (-.030, s.seat - .0185), (-.050, s.seat - .0080), (-f + .036, s.seat - .0040), (-f + .012, s.seat - .0010), (-f + .003, s.seat + .0040), (-f, s.seat + .0120)]; p, n, u = lathe(curve(well, 3), 112); OUT.append((*face_out(p, n, u, lambda p: np.stack([0 * p[:, 0], -p[:, 1], -p[:, 2]], 1)), np.full(len(p) // 3, 'rimdark')))
        def put(prof, seg, at, m, flat=False):
            p, n, u = lathe(prof, seg); p, n, u = face_out(p, n, u, lambda p: np.stack([p[:, 0] - np.mean([q[0] for q in prof]) * .98, p[:, 1], p[:, 2]], 1))
            if flat: t = p.reshape(-1, 3, 3); g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); n = np.repeat(g, 3, 0)
            OUT.append((p + np.array([0, *at]), n, u, np.full(len(p) // 3, m)))
        h = s.hub
        for k in range(5): # long open racing nuts, with the stud's end showing
            t = k * 2 * PI / 5; at = (LUG * np.sin(t), LUG * np.cos(t)); put([(h - .0195, .0126), (h - .0165, .0126), (h - .0150, .0112)], 20, at, 'accent'); put([(h - .0155, .0102), (h + .0160, .0102), (h + .0178, .0088), (h + .0178, .0064), (h + .010, .0062)], 6, at, 'accent', True); put([(h + .0100, .0060), (h + .0122, .0060), (h + .0130, .0050), (h + .0130, 0)], 12, at, 'nut')
        put([(h - .0290, .0362), (h - .0235, .0360), (h - .0225, .0350), (h - .0225, .0305), (h - .0100, .0300), (h - .0070, .0282), (h - .0058, .0240), (h - .0066, .0140), (h - .0066, 0)], 48, (0, 0), 'nut'); t = 2 * PI / 12; r = s.seat - .014; put([(s.end - .012, .0030), (s.end + .012, .0030), (s.end + .013, .0040), (s.end + .021, .0040), (s.end + .022, .0030), (s.end + .022, 0)], 12, (r * np.sin(t), r * np.cos(t)), 'rubber')
    def tyre(s, OUT):
        """Two wide grooves round it, long slots that sweep back across the shoulders, short ones in the middle rib: a sports tyre for hot, dry tarmac."""
        H, R = s.tread, s.free; G = np.array([-.30, .30]) * H * 1.02; keep = np.unique(np.concatenate([np.linspace(-H, H, 25)] + [c + q * np.array([.0040, .0050, .0068]) for c in G for q in (1, -1)]).round(5)); n = s.pitch; gap = 2 * PI * R / n
        ph = np.unique(np.round(np.concatenate([np.linspace(0, 1, 7), [(m + q * (h + o) / gap) % 1 for m, h in ((0, .0036), (.5, .0016)) for q in (1, -1) for o in (-.0010, .0002, .0016)]]), 5)); ph = ph[ph < 1]; side = lambda c: np.abs(c) / H; slant = lambda c: np.sign(c) * (.95 * side(c) + .35 * side(c) ** 2) * .034 / gap * 1.0
        row = np.concatenate([(np.arange(n)[:, None] + ph[None]).reshape(-1), [n]]); C, Q = np.meshgrid(keep, row); y = Q - slant(C); TH = y / n * 2 * PI
        def depth(c, y):
            g = np.min(np.abs(c[..., None] - G), -1); main = sm(.0064, .0042, g) * .0066; e = side(c); near = lambda v, half: sm(half + .0014, half - .0008, np.abs((v + .5) % 1 - .5) * gap); t = y + slant(c)
            slot = near(t, .0036) * sm(.40, .46, e) * .0058; nick = near(t + .5, .0016) * (sm(.62, .68, e) * .0040 + sm(.15, .12, e) * sm(.00, .02, e) * .0); mid = near(t + .5, .0016) * sm(.17, .13, e) * .0042; return np.maximum.reduce([main, slot, nick, mid])
        crown = lambda c: R - .0036 * side(c) ** 2.2 - .0072 * sm(.80, 1., side(c)) ** 1.6; D = depth(C, y); Rr = crown(C) - D; e1 = 2e-4; dc = (crown(C + e1) - depth(C + e1, y) - crown(C - e1) + depth(C - e1, y)) / (2 * e1); dy = 2 * PI / n; dt = -(depth(C, y + e1 / dy) - depth(C, y - e1 / dy)) / (2 * e1)
        er, et = np.stack([0 * TH, np.sin(TH), np.cos(TH)], -1), np.stack([0 * TH, np.cos(TH), -np.sin(TH)], -1); P = er * Rr[..., None]; P[..., 0] = C; N = er - dc[..., None] * np.array([1., 0, 0]) - (dt / Rr)[..., None] * et; N /= np.linalg.norm(N, axis=-1, keepdims=True); p, nn, u = sheet(P, N, np.stack([TH / (2 * PI) * n, C / .2 + .5], -1)); hh = sheet(np.repeat(D[..., None], 3, -1), N, np.stack([D, D], -1))[2][:, 0].reshape(-1, 3).mean(1); OUT.append((p, nn, u, np.where(hh > .0022, 'groove', 'tread')))
        # the walls: bead, the rib that guards the rim, the belly, the shoulder, and the ends of the slots cut into it
        k = s.wall / .1232; edge = R - .0108; q = [(s.half - .0120, .2170), (s.half - .0060, .2262), (s.half - .0018, .2325), (.1192 * k, .2378), (.1180 * k, .2415), (.1203 * k, .2500), (.1226 * k, .2640), (.1232 * k, .2770), (.1214 * k, .2900), (.1168 * k, .3010)]; q = [(a, float(s.map(np.array(b)))) for a, b in q] + [(H + (.1168 * k - H) * .52, edge - .0062), (H, edge)]
        for z in (1, -1): c = curve(q, 5) * [z, 1]; p, nn, u = lathe(c, 176); f = np.repeat((nn * np.stack([np.sign(z) * np.ones(len(p)), p[:, 1], p[:, 2]], 1)).reshape(-1, 3, 3).sum((1, 2)) < 0, 3); nn = np.where(f[:, None], -nn, nn); o = np.arange(len(p)); o[f] = o[f] // 3 * 3 + 2 - o[f] % 3; OUT.append((p[o], nn[o], u[o] * [z, 1], np.full(len(p) // 3, 'side')))
FRONT = Wheel(seat=.2286, half=.1285, free=.3266, wall=.1262, tread=.1130, mount=.010, pitch=36); REAR = Wheel(seat=.2413, half=.1412, free=.3411, wall=.1438, tread=.1330, mount=-.004, pitch=37)
if __name__ == '__main__':
    for w, k in ((FRONT, 'F'), (REAR, 'R')):
        OUT = []; r = w.inner + .016; p, n, t = solid(w.face, [w.hub - .046, -r, -r], [w.half + .002, r, r]); w.turned(OUT); w.tyre(OUT); P, N, U, M = (np.concatenate([o[i] for o in OUT]) for i in range(4)); parts = [('rim', p, n, np.zeros((len(p), 2)), t)]; seen = np.repeat(M, 3)
        for m in np.unique(M): f = seen == m; parts.append((str(m), *weld(P[f], N[f], U[f])))
        slab(sys.argv[1] + k, 'wheel0', parts); print(k, {q[0]: len(q[4]) for q in parts})
