"""New eyes: a clean eyeball with the bulge of the cornea on it (its white, its iris and the clear lens in front are worked out in the shader), and every eyelash and every hair of the brows on its own. They take the place of the flat cards and the photographed ball.
Kind 5: the ball. Kind 9: a single hair, five points long; its normal slot holds the way it runs, its picture position the direction the skin under it faces."""
import numpy as np; from scipy.spatial import cKDTree; from hair import unit, islands, spread
HALF = np.array([15.0, 14.5, 11.7]) / 1000; AXIS = np.array([1.8, -1.7]) / 1000; APEX, ROUND = 12.9 / 1000, 7.8 / 1000 # half the ball's width, height and depth; where the iris sits; how far the cornea comes forward and its radius
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def oct(n): # a direction in two numbers, 0 to 1 (common.wgsl)
    n = n / np.abs(n).sum(1, keepdims=True); e = n[:, :2].copy(); b = n[:, 2] < 0; e[b] = (1 - np.abs(n[b][:, 1::-1])) * np.where(n[b][:, :2] >= 0, 1, -1); return e * .5 + .5
def rim(p, t, up):
    """The line the lashes grow from: the edge of their old card that lies on the lid."""
    E = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; r = np.linspace(0, 1, 20)[:, None, None]; q = (p[e[:, 0]] * (1 - r) + p[e[:, 1]] * r).reshape(-1, 3); return q
def fibres(P, tone, nn, thick, src):
    n, m = P.shape[:2]; T = np.gradient(P, axis=1); T = unit(T.reshape(-1, 3)).reshape(P.shape); v = dict(p=np.repeat(P[:, :, None], 2, 2).reshape(-1, 3), n=np.repeat(T[:, :, None], 2, 2).reshape(-1, 3), side=np.tile([-1., 1.], n * m), uv=np.repeat(oct(nn), m * 2, 0), ao=np.full(n * m * 2, thick), along=np.tile(np.repeat(np.linspace(0, 1, m), 2), n), tone=np.repeat(tone, m * 2), src=np.repeat(src, m * 2, 0) if src is not None else None)
    a = (np.arange(n)[:, None] * m * 2 + np.arange(m - 1)[None] * 2).ravel(); return v, np.concatenate([np.stack([a, a + 1, a + 2], 1), np.stack([a + 1, a + 3, a + 2], 1)])
def wall(q, side):
    """How far from its middle the eyeball reaches in each direction q (from there), with the bulge of the cornea wherever a glance to the side could have taken it."""
    dr = unit(q); re = 1 / np.linalg.norm(dr / HALF, axis=1); best = re.copy()
    for yaw in np.radians((-24, -12, 0, 12, 24)):
        for pitch in np.radians((-10, 0, 14)):
            z = APEX - ROUND; o = np.array([AXIS[0] * side + z * np.sin(yaw), AXIS[1] - z * np.sin(pitch), z * np.cos(yaw) * np.cos(pitch)]); B = dr @ o; D = B * B - (o @ o - ROUND ** 2); best = np.maximum(best, np.where((D > 0) & (dr[:, 2] > 0), B + np.sqrt(np.maximum(D, 0)), 0))
    return best
def turn(v, a): # about the axis from ear to ear, downwards; a: one angle for each
    c, s = np.cos(a), np.sin(a); return np.stack([v[..., 0], v[..., 1] * c - v[..., 2] * s, v[..., 1] * s + v[..., 2] * c], -1)
def remake(d, F, who, alpha):
    rng = np.random.default_rng(7); old = who == 'older'; p, k, T = d['p'], d['k'].astype(int), d['tris'].astype(int); kt = k[T[:, 0]]; mid = F['eyes'][:, 0].mean(); V, I, near, upper = [], [], [], []; base = len(p); cloud, cn = spread(p, unit(d['n']), T[kt == 0][np.abs(p[T[kt == 0]].mean(1)[:, 1] - F['eyes'][0, 1]) < .05], 90000, rng); tree = cKDTree(cloud); under = [[], []]
    def add(v, t, group): # `group`: the old points whose movements these follow
        nonlocal base; V.append(v); I.append(t + base); near.append(group); base += len(v['p']); upper.append(None)
    lids = {}
    for e in (0, 1):
        c, s = F['eyes'][e], 1 if F['eyes'][e, 0] > mid else -1
        for up in (1, 0): # the lashes
            t = T[kt == 7]; m = (np.sign(p[t].mean(1)[:, 0] - mid) == s); t = t[m]; u, q, l = islands(p, t); ys = [u[l == i][:, 1].mean() for i in range(l.max() + 1)]; i = int(np.argmax(ys) if up else np.argmin(ys)); t = t[l[q[:, 0]] == i]; b = (rim(p, t, up) - c) * [s * 1000, 1000, 1000]
            x = np.linspace(-10.5 if up else -9., 13.4, 60); j = [np.flatnonzero(np.abs(b[:, 0] - a) < .6) for a in x]; j = np.array([w[np.argmin(b[w][:, 1] * (1 if up else -1))] for w in j]); fy, fz = np.polyfit(b[j][:, 0], b[j][:, 1], 5), np.polyfit(b[j][:, 0], b[j][:, 2], 5); lids[e, up] = fy
            n = (165 if up else 80) + (0 if old else 35); a = np.sort(np.clip(rng.uniform(0, 1, n) + .012 * np.sin(rng.uniform(0, 1, n) * 40), 0, 1)) ** (.9 if up else 1.); a = x[0] + 1.2 + a * (x[-1] - x[0] - 1.4); root = np.stack([a, np.polyval(fy, a) + rng.normal(0, .16, n) + (-.55 if up else .30), np.polyval(fz, a) + rng.normal(0, .22, n) + .55], 1); out = unit(root / HALF ** 2 / 1e6); r = (a - x[0]) / (x[-1] - x[0]); L = (6.3 if old else 8.0) * (.50 + .50 * smooth(0, .55, r)) if up else (3.7 if old else 4.3) * (.55 + .45 * smooth(0, .6, r)); L = L * rng.uniform(.55, 1.08, n)
            fan = (a - 1.5) / 13 * (.62 if up else .5) + rng.normal(0, .07, n); w = np.linspace(0, 1, 5)[None, :, None]; lift = np.array([0, 1., 0]); P = root[:, None] + L[:, None, None] * ((out[:, None] * (w - .28 * w ** 2) + lift * (-.16 * w + .78 * w ** 2) if up else out[:, None] * (.75 * w - .1 * w ** 2) - lift * (.42 * w + .10 * w ** 2)) + np.array([1., 0, 0]) * fan[:, None, None] * w)
            g = np.sort(rng.choice(n, n // 3, replace=False)); lead = g[np.abs(a[:, None] - a[g][None]).argmin(1)]; P += (P[lead][:, -1:] - P[:, -1:]) * w ** 1.6 * rng.uniform(.2, .75, n)[:, None, None]
            v, ti = fibres(P * [s / 1000, .001, .001] + c, rng.random(n) * .35, unit(out * [s, 1, 1]), 1., None); add(v, ti, np.unique(t)); upper[-1] = (e, s, n) if up else None; under[1].append(root * [s / 1000, .001, .001] + c)
        t = T[kt == 6]; t = t[np.sign(p[t].mean(1)[:, 0] - mid) == s]; S = alpha.shape[0]; A = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1); i = rng.choice(len(t), 30000, p=A / A.sum()); b = rng.dirichlet((1, 1, 1), 30000); q = (p[t[i]] * b[..., None]).sum(1); uv = (d['uv'][t[i]] * b[..., None]).sum(1); al = alpha[(uv[:, 1] * S).astype(int).clip(0, S - 1), (uv[:, 0] * S).astype(int).clip(0, S - 1)] / 255.
        x = (q[:, 0] - mid) * s; keep = al > .25; x0, x1 = np.percentile(x[keep], (1, 99)); r = np.clip((x - x0) / (x1 - x0), 0, 1); fy = np.polyfit(r[keep], q[keep][:, 1], 3); hh = np.std(q[keep][:, 1] - np.polyval(fy, r[keep])) * 1.75; v01 = np.clip((q[:, 1] - np.polyval(fy, r)) / hh, -1.3, 1.3); n = 700 if old else 600; pr = np.where(keep, al, 0) * (.55 + .45 * smooth(0, .22, r)) * np.exp(-(v01 / 1.05) ** 4); i = rng.choice(len(q), n, p=pr / pr.sum(), replace=False); q, r, v01 = q[i], r[i], v01[i]
        ang = np.radians(np.interp(r, [0, .12, .35, .65, 1], [78, 58, 30, 6, -16]) - v01 * np.interp(r, [0, .3, 1], [4, 15, 8]) + rng.normal(0, 3.2, n)); L = np.interp(r, [0, .2, .6, 1], [5.0, 6.8, 7.2, 4.6]) / 1000 * rng.uniform(.60, 1.1, n) * (1.0 if old else .92); w = unit(np.stack([np.cos(ang) * s, np.sin(ang), np.zeros(n)], 1)); at = q.copy(); P = []
        for m in range(5):
            _, j = tree.query(at); nn = cn[j]; P.append(cloud[j] + nn * (.0008 * np.sin(np.pi * m / 5.2) * rng.uniform(.5, 1.2, n) + (-.0002 if m == 0 else .00015))[:, None]); w = unit(w - nn * np.sum(w * nn, 1, keepdims=True)); at = cloud[j] + w * (L / 4)[:, None]
        P = np.stack(P, 1); P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4; nn = cn[tree.query(P[:, 2])[1]]; v, ti = fibres(P, .35 + rng.random(n) * .65, nn, .44, None); add(v, ti, np.unique(t)); under[0].append(P[:, ::2].reshape(-1, 3))
        # the ball: rings round the line of sight
        th = np.radians(np.concatenate([np.linspace(0, 60, 25), np.linspace(66, 118, 8)])); ph = np.linspace(0, 2 * np.pi, 41)[:-1]; a, b = np.meshgrid(th[1:], ph, indexing='ij'); dr = np.concatenate([[[0, 0, 1.]], np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3)]); o = np.array([AXIS[0] * s, AXIS[1], APEX - ROUND]); re = 1 / np.linalg.norm(dr / HALF, axis=1); B = dr @ o; D = B * B - (o @ o - ROUND ** 2); rc = np.where(D > 0, B + np.sqrt(np.maximum(D, 0)), 0); h = .0003; x = np.maximum(re, rc) + np.maximum(h - np.abs(re - rc), 0) ** 2 / (4 * h); q = dr * x[:, None]; nn = unit(q / HALF ** 2)
        X, Y = q[:, 0] * s * 1000, q[:, 1] * 1000; X = np.clip(X, -10, 13); hi, lo = np.polyval(lids[e, 1], X), np.polyval(lids[e, 0], X); ao = .26 + .74 * smooth(-1.2, 3.6, hi - Y) * (.55 + .45 * smooth(-1., 1.6, Y - lo)) * (.6 + .4 * smooth(0, 4, np.minimum(q[:, 0] * s * 1000 + 10.5, 13.6 - q[:, 0] * s * 1000)))
        R, C = len(th) - 1, len(ph); i, j = np.meshgrid(np.arange(R - 1), np.arange(C), indexing='ij'); a0 = 1 + i * C + j; a1 = 1 + i * C + (j + 1) % C; quad = np.concatenate([np.stack([a0, a0 + C, a1], -1).reshape(-1, 3), np.stack([a1, a0 + C, a1 + C], -1).reshape(-1, 3)]); cap = np.stack([np.zeros(C, int), 1 + np.arange(C), 1 + (np.arange(C) + 1) % C], 1)
        add(dict(p=q + c, n=nn, side=np.zeros(len(q)), uv=np.zeros((len(q), 2)), ao=ao, along=np.zeros(len(q)), tone=np.zeros(len(q)), ball=True), np.concatenate([cap, quad]), None)
    cat = lambda f: np.concatenate([f(v) for v in V]); ball = cat(lambda v: np.full(len(v['p']), 'ball' in v)); n0 = len(p); src = np.zeros((base - n0, 3), int); wt = np.zeros((base - n0, 3)); o = 0
    for v, g in zip(V, near):
        m = len(v['p'])
        if g is None: src[o:o + m] = int(np.flatnonzero(k == 5)[0]); wt[o:o + m] = 1 / 3
        else: dd, i = cKDTree(p[g]).query(v['p'], k=3); w = 1 / (dd + 2e-4) ** 2; src[o:o + m] = g[i]; wt[o:o + m] = w / w.sum(1, keepdims=True)
        o += m
    out = {**d, 'p': np.concatenate([p, cat(lambda v: v['p'])]).astype('f4'), 'n': np.concatenate([d['n'], cat(lambda v: v['n'])]).astype('f4'), 'uv': np.concatenate([d['uv'], cat(lambda v: v['uv'])]).astype('f4'), 'ao': np.concatenate([d['ao'], cat(lambda v: v['ao'])]).astype('f4'), 'k': np.concatenate([d['k'], np.where(ball, 5, 9)]).astype('f4'), 'j': np.concatenate([d['j'], d['j'][src[:, 0]]]), 'w': np.concatenate([d['w'], d['w'][src[:, 0]]])}
    out['side'] = np.concatenate([np.zeros(n0), cat(lambda v: v['side'])]); out['edge'] = np.concatenate([d['edge'], np.stack([cat(lambda v: v['along']), cat(lambda v: v['tone'])], 1)]); out['tris'] = np.concatenate([T[~np.isin(kt, (5, 6, 7))], np.concatenate(I)])
    # how wet the skin is: the rims of the lids, where they touch the ball
    sk = np.flatnonzero(k == 0)
    for c in F['eyes']: g = np.linalg.norm((p[sk] - c) / (HALF + .0004), axis=1); f = (p[sk] - c)[:, 2] > 0; out['edge'][sk, 0] = np.maximum(out['edge'][sk, 0], np.where(f, 1 - smooth(1.0, 1.075, g), 0))
    # how thin the flesh is here: ears, the wings of the nose, lips and lids let light through
    sk = sk[p[sk][:, 1] > F['eyes'][0, 1] - .10]; far = np.full(len(sk), .02); nv = unit(d['n'][sk]); every, en = spread(p, unit(d['n']), T[kt == 0][p[T[kt == 0]].mean(1)[:, 1] > F['eyes'][0, 1] - .12], 160000, rng); full = cKDTree(every)
    for t in np.arange(.0012, .0095, .0005)[::-1]: dd, i = full.query(p[sk] - nv * t); hit = (dd < .0011) & (np.sum(en[i] * nv, 1) < -.25); far[hit] = t
    out['edge'][sk, 1] = 1 - smooth(.0025, .0085, far); print('thin', (far < .006).sum(), 'of', len(sk))
    F = dict(F)
    for q in [str(x) for x in F['names']]:
        i = F[q + '_i'].astype(int); a = np.zeros((n0, 3)); a[i] = F[q + '_p']; g = (a[src] * wt[..., None]).sum(1); g[ball] = 0; m = np.flatnonzero(np.linalg.norm(g, axis=1) > 1e-5); F[q + '_i'] = np.concatenate([i, m + n0]); F[q + '_p'] = np.concatenate([F[q + '_p'], g[m]]); F[q + '_n'] = np.concatenate([F[q + '_n'], np.zeros((len(m), 3))])
    # a blink. The lid is moved in a straight line from open to shut, but the ball under it is round: halfway it has to be lifted over it, by the movement 'arc'. And the lashes are hinged on it: they turn down with it
    n1 = len(out['p']); P0 = out['p'].astype(float); K = np.concatenate([d['k'], np.where(ball, 5, 9)]); full = lambda q, z='_p': np.stack([np.bincount(F[q + '_i'].astype(int), F[q + z][:, c], n1) for c in range(3)], 1)
    def keep(q, a, nn): m = np.flatnonzero((np.linalg.norm(a, axis=1) > 1e-5) | (np.linalg.norm(nn, axis=1) > 1e-4)); F[q + '_i'], F[q + '_p'], F[q + '_n'] = m, a[m], nn[m]
    hinge = {'blinkL': 1.12, 'blinkR': 1.12, 'down': .42, 'up': -.12, 'wide': -.10, 'squint': .12}; bent = {q: (full(q), full(q, '_n')) for q in hinge if q + '_i' in F}; names = [str(x) for x in F['names']]
    for q in ('blinkL', 'blinkR'):
        a, nn = bent[q]; sk = np.flatnonzero((K == 0) & (np.linalg.norm(a, axis=1) > .0004)); e = int(np.argmin([abs(np.average(P0[sk][:, 0], weights=np.linalg.norm(a[sk], axis=1)) - F['eyes'][i, 0]) for i in (0, 1)])); c, s = F['eyes'][e], 1 if F['eyes'][e, 0] > mid else -1
        r0 = np.linalg.norm(P0[sk] - c, axis=1); on = (P0[sk] - c)[:, 2] > .002; sk, r0 = sk[on & (r0 < .021)], r0[on & (r0 < .021)]; end = P0[sk] + a[sk] - c; r1 = np.linalg.norm(end, axis=1); need = wall(end, s) + .00045; push = np.maximum(need - r1, 0) * smooth(.0004, .0025, np.linalg.norm(a[sk], axis=1)); a[sk] += end / r1[:, None] * push[:, None]
        arc = np.zeros((n1, 3)); half = P0[sk] + a[sk] * .5 - c; rh = np.linalg.norm(half, axis=1); want = np.maximum((r0 + r1 + push) / 2, wall(half, s) + .00045); lift = np.clip(want - rh, 0, .005) * smooth(.0004, .0025, np.linalg.norm(a[sk], axis=1)); arc[sk] = half / rh[:, None] * lift[:, None]; print(q, 'lid points', len(sk), 'lifted by up to', (lift.max() * 1000).round(2), 'mm, shut', (push.max() * 1000).round(2)); bent['arc' + q[-1]] = (arc, np.zeros((n1, 3))); names.append('arc' + q[-1])
    o = n0; skin = np.flatnonzero(K == 0); tree = cKDTree(P0[skin])
    for v, up in zip(V, upper):
        m = len(v['p'])
        if up:
            e, s, n = up; ids = np.arange(o, o + m).reshape(n, 10); root = P0[ids[:, :2]].mean(1); arm = P0[ids] - root[:, None]; tan = out['n'][ids].astype(float); _, i = tree.query(root, k=4); i = skin[i]
            for q, (a, nn) in list(bent.items()):
                mine = np.linalg.norm(a[i], axis=2).max() > 1e-5
                if q[:3] == 'arc': b = bent['blink' + q[-1]][0]; mine = np.linalg.norm(b[i], axis=2).max() > .002; th = hinge['blinkL'] if mine else 0; a[ids] = a[i].mean(1)[:, None] + turn(arm, np.full(arm.shape[:2], th / 2)) - (arm + turn(arm, np.full(arm.shape[:2], th))) / 2
                elif mine: th = np.full(arm.shape[:2], hinge[q]); a[ids] = a[i].mean(1)[:, None] + turn(arm, th) - arm; nn[ids] = turn(tan, th) - tan
        o += m
    for q, (a, nn) in bent.items(): keep(q, a, nn)
    F['names'] = np.array(names); F['low'] = np.concatenate([F['low'], np.zeros(n0)])[:n0]; low = (F['low'][src] * wt).sum(1); low[ball] = 0; F['low'] = np.concatenate([F['low'], low]); return out, F, [np.concatenate(u) for u in under]
