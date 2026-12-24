"""Packs the two people for the game: <who>.bin (what they are made of) and two pictures each."""
import json, os, sys, numpy as np; from PIL import Image, ImageDraw; from scipy import ndimage; from groom import grow; from eyes import remake, smooth; from scipy.spatial import cKDTree
O = '/Volumes/External/code/tmp/new-claude/tramontane/public/assets/folk/'; os.makedirs(O, exist_ok=True)
def calm(c, d, much):
    """Freckles, not a rash: seen from arm's length the made skin's dark spots are too many and too dark, so each keeps only a part of itself. Pores, lips and the lines round the eyes stay."""
    S = c.shape[0]; T = d['tris'].astype(int); T = T[d['k'][T[:, 0]] == 0]; m = Image.new('L', (S, S)); g = ImageDraw.Draw(m)
    for q in d['uv'][T] * S: g.polygon([tuple(v) for v in q], fill=255)
    skin = np.array(m) > 0; x = c.astype(float); L = x.mean(2); near = ndimage.gaussian_filter(L * skin, 9) / np.maximum(ndimage.gaussian_filter(skin.astype(float), 9), 1e-3); full = np.stack([ndimage.grey_closing(x[:, :, k], size=(15, 15)) for k in range(3)], 2); full = np.minimum(full, np.stack([ndimage.gaussian_filter(x[:, :, k] * skin, 7) / np.maximum(ndimage.gaussian_filter(skin.astype(float), 7), 1e-3) for k in range(3)], 2) * 1.03)
    deep = near - L; rough = ndimage.gaussian_filter(np.abs(deep) * skin, 26) / np.maximum(ndimage.gaussian_filter(skin.astype(float), 26), 1e-3); spot = np.clip((deep - 3) / 8, 0, 1) * skin * np.clip((9 - rough) / 4, 0, 1); spot = ndimage.gaussian_filter(spot, .8)[:, :, None] * much; return np.round(np.clip(x + np.maximum(full - x, 0) * spot, 0, 255)).astype('u1')
def cuffs(d):
    """A sleeve is not a pipe with a sharp end: the knitting is folded over at the wrist and goes back inside. Also tells the drawing which points belong to a sleeve (there the stitches run along the arm) and how far each is from the end of it."""
    B = [str(b) for b in d['bones']]; arm = np.array([any(q in b for q in ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')) for b in B]); T = d['tris'].astype(int); p = d['p']; s = (arm[d['j'].astype(int)] * d['w']).sum(1); s[d['k'] != 1] = 0; d['edge'] = np.zeros((len(p), 2), 'f4')
    t = T[d['k'][T[:, 0]] == 1]; E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); ids = {}; w = np.array([ids.setdefault(tuple(q), len(ids)) for q in np.round(p, 5).tolist()]); a = np.sort(w[E], 1); key = a[:, 0] * len(p) + a[:, 1]; u, c = np.unique(key, return_counts=True); ends = E[np.isin(key, u[c == 1]) & (s[E[:, 0]] > .5) & (s[E[:, 1]] > .5)]
    add = {q: [] for q in ('p', 'n', 'uv', 'j', 'w', 'k', 'ao', 'edge')}; more = []; n = len(p); lip = p[np.unique(ends)]
    far = np.array([np.linalg.norm(lip - q, axis=1).min() if len(lip) else 1. for q in p]); on = d['k'] == 1; d['edge'][on, 0] = np.clip(s[on], 0, 1); d['edge'][on, 1] = np.clip(far[on] / .25, 0, 1)
    for side in (1, -1): # each wrist's ring
        e = ends[(p[ends[:, 0], 0] - np.median(lip[:, 0])) * side > 0] if len(ends) else ends
        if not len(e): continue
        v = np.unique(e); mid = p[v].mean(0); q = p[v] - mid; ax = np.linalg.svd(q)[2][2]; body = p[(s > .9)]; near = body[np.linalg.norm(body - mid, axis=1) < .10]; ax = ax * np.sign(((mid - near.mean(0)) @ ax) or 1.); at = {}
        for i in v.tolist():
            r = p[i] - mid; r = r - ax * (r @ ax); o = r / max(np.linalg.norm(r), 1e-6); at[i] = []
            for out, along, nr in ((.0012, .0016, o * .7 + ax * .7), (-.0010, .0028, ax), (-.0034, .0012, ax * .6 - o * .8), (-.0050, -.0160, -o)):
                at[i].append(n); n += 1; add['p'].append(p[i] + o * out + ax * along); add['n'].append(nr / np.linalg.norm(nr)); add['uv'].append(d['uv'][i]); add['j'].append(d['j'][i]); add['w'].append(d['w'][i]); add['k'].append(1); add['ao'].append(d['ao'][i] * (1., .8, .35, .05)[len(at[i]) - 1]); add['edge'].append((1., 0.))
        for i, j in e.tolist():
            A, B_ = [i] + at[i], [j] + at[j]
            for k in range(4): more += [(j, i, A[k + 1])] if False else [(B_[k], A[k], A[k + 1]), (B_[k], A[k + 1], B_[k + 1])]
        print('cuff', side, len(e), 'edges, wrist', np.linalg.norm(q, axis=1).mean().round(3))
    for q, x in add.items(): d[q] = np.concatenate([d[q], np.array(x, 'f4').reshape((-1,) + d[q].shape[1:])]) if x else d[q]
    d['tris'] = np.concatenate([d['tris'].astype('u4'), np.array(more, 'u4').reshape(-1, 3)]); return d
def scalp(c, d, h, brow, lash):
    """The shade of the hair on the skin it grows from, painted into the picture of the skin: soft at the hairline, nearly the hair's own colour under the thick of it."""
    S = c.shape[0]; T = d['tris'].astype(int); T = T[d['k'][T[:, 0]] == 0]; T = T[d['p'][T].mean(1)[:, 1] > h.mid[1] - .13]; o = c.astype('f4') / 255; m = np.zeros((S, S), 'f4'); X, Y, W = [], [], []
    for t in T:
        a = d['uv'][t] * S; lo = np.floor(a.min(0) - 1.5).astype(int).clip(0, S - 1); hi = np.ceil(a.max(0) + 1.5).astype(int).clip(0, S - 1); x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); q = np.stack([x + .5, y + .5], -1).reshape(-1, 2); e = np.linalg.det(np.c_[a, np.ones(3)])
        if abs(e) < 1e-6: continue
        b = np.c_[q, np.ones(len(q))] @ np.linalg.inv(np.c_[a, np.ones(3)]); on = (b > -.12).all(1); b = np.clip(b[on], 0, 1); b /= b.sum(1, keepdims=True); X.append(x.ravel()[on]); Y.append(y.ravel()[on]); W.append(b @ d['p'][t])
    X, Y, W = np.concatenate(X), np.concatenate(Y), np.concatenate(W); u = np.maximum(h.under(W), np.maximum(.20 * smooth(.0030, .0004, cKDTree(brow).query(W)[0]), .62 * smooth(.0013, .0002, cKDTree(lash).query(W)[0]))); np.maximum.at(m, (Y, X), u.astype('f4')); rng = np.random.default_rng(1); grain = ndimage.gaussian_filter(rng.normal(size=(S, S)), .8) * 2.; m = ndimage.gaussian_filter(m, 1.6); k = np.clip(m * (1 + .05 * grain), 0, 1)[..., None]; dark = np.array([.165, .125, .100]); return np.round((o * (1 - k * .96) + dark * k * .96) * 255).astype('u1')
for who in ('older', 'younger'):
    raw = np.load(who + '.npz'); d = cuffs(dict(raw)); d['tris'] = d['tris'][d['k'][d['tris'][:, 0].astype(int)] != 4]; al = np.array(Image.open(who + '-a.png').convert('L')); d, F, shade = remake(d, dict(np.load(who + '-face.npz')), who, al); n = len(d['p']); T = d['tris'].astype('u4')
    # nothing that hides behind the lips, and triangles with no area
    a = d['p'][T]; big = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-10; big |= d['k'][T[:, 0]] == 9; T = T[big]; k = d['k'][T[:, 0]]
    T = T[np.argsort(np.where(k == 9, 1, 0), kind='stable')]; solid = int((d['k'][T[:, 0]] != 9).sum()) * 3
    order = np.full(n, -1, 'i8'); flat = T.ravel(); u, first = np.unique(flat, return_index=True); u = u[np.argsort(first)]; names = [str(x) for x in F['names']]; moved = np.zeros(n, bool)
    for q in names: moved[F[q + '_i'][np.linalg.norm(F[q + '_p'], axis=1) > .00015]] = True
    u = np.concatenate([u[moved[u]], u[~moved[u]]]); M = int(moved[u].sum()); order[u] = np.arange(len(u)); I = order[flat].astype('u4'); n = len(u); g = lambda key: d[key][u]
    V = np.zeros(n, dtype=[('p', '<f4', 3), ('n', 'i1', 4), ('uv', '<u2', 2), ('j', 'u1', 4), ('w', 'u1', 4), ('k', 'u1', 4)]); assert V.itemsize == 32
    V['p'] = g('p') - F['low'][u][:, None] * np.array([0, .0032, .0012]); N = g('n'); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); V['n'][:, :3] = np.round(N * 127); V['n'][:, 3] = np.round(g('side') * 127); V['uv'] = np.round(np.clip(g('uv'), 0, 1) * 65535); V['j'] = g('j'); kd, x = g('k').astype(int), g('p')[:, 0]; nb = len(d['bones']); ey = F['eyes']; mid = ey[:, 0].mean()
    for e in (0, 1): V['j'][(kd == 5) & ((x > mid) == (e == 0))] = [nb + e, 0, 0, 0]
    w = np.round(g('w') * 255).astype(int); w[:, 0] += 255 - w.sum(1); w[kd == 5] = [255, 0, 0, 0]; V['w'] = np.clip(w, 0, 255); V['k'][:, 0] = g('k'); V['k'][:, 1] = np.round(np.clip(np.where(kd == 8, .33 * np.clip(1.05 - (g('p')[kd == 8][:, 2].max() - g('p')[:, 2]) / .020, .06, 1), g('ao')), 0, 1) * 255)
    V['k'][:, 2:] = np.round(np.clip(g('edge'), 0, 1) * 255) # wool: sleeve or not, how far from the cuff
    # what the face can do: for each movement which points, how far (its own scale), and how their normals turn
    face, blob = [], b''
    for q in names:
        i, a, b = order[F[q + '_i']], F[q + '_p'], F[q + '_n']; ok = (i >= 0) & (np.linalg.norm(a, axis=1) > .00015); i, a, b = i[ok], a[ok], b[ok]; s = np.argsort(i); i, a, b = i[s], a[s], b[s]; sp = float(np.abs(a).max()) / 127; sn = max(float(np.abs(b).max()), 1e-6) / 127
        r = np.zeros(len(i), dtype=[('i', '<u2'), ('p', 'i1', 3), ('n', 'i1', 3)]); r['i'] = i; r['p'] = np.round(a / sp); r['n'] = np.round(b / sn); face.append([q, len(i), sp, sn]); blob += r.tobytes()
    P, hn, tone, deep, thin, hd = grow(raw, who); grid = 5e-5; lo = P.min((0, 1)) - .001; Q = np.round((P - lo) / grid).astype('i4'); Q[:, 1:] -= Q[:, :-1].copy(); assert np.abs(Q).max() < 32767; strands = Q.transpose(2, 1, 0).astype('<i2').tobytes() + np.round(hn * 127).astype('i1').T.tobytes() + b''.join(np.round(np.clip(q, 0, 1) * 255).astype('u1').tobytes() for q in (tone, thin, deep[:, -1])); body = solid
    assert M < 65536; hb = [str(b) for b in d['bones']].index('head'); head = dict(body=body, vertices=n, indices=int(len(I)), solid=solid, moved=M, face=face, hair=dict(n=len(P), points=P.shape[1], grid=grid, lo=[round(float(x), 5) for x in lo], after=len(blob)), bones=[str(b) for b in d['bones']] + ['eye_l', 'eye_r'], parent=[int(p) for p in d['parent']] + [hb, hb], joint=[[round(float(x), 4) for x in j] for j in np.concatenate([d['joint'], ey])]); h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(4 + len(h)) % 4)
    open(O + who + '.bin', 'wb').write(len(h).to_bytes(4, 'little') + h + V.tobytes() + I.tobytes() + blob + strands)
    c = calm(np.array(Image.open(who + '-c.png').convert('RGB')), d, .5 if who == 'younger' else .3); c = scalp(c, d, hd, *shade); al = np.array(Image.open(who + '-a.png').convert('RGB'))[:, :, 0]; Image.fromarray(np.dstack([c, al])).save(O + who + '-c.webp', quality=88, method=6, exact=True, alpha_quality=80); Image.open(who + '-n.png').convert('RGB').save(O + who + '-n.webp', quality=88, method=6)
    print(who, n, 'moved', M, 'face kB', len(blob) // 1000, len(I) // 3, solid // 3, [f'{f}: {os.path.getsize(O + f) // 1000} kB' for f in (who + '.bin', who + '-c.webp', who + '-n.webp')])
