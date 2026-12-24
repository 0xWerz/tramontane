"""Puts everything that stands beside the coast road into one file: public/assets/land/things.bin.
usage: uv run --with numpy python pack.py <folder with make.py's npz files> <folder with the people's npz files> <public/assets/land>
The file: length of the header (4 bytes), the header (JSON), points of 20 bytes, then triangles (32 bit). A point: place 3 x 16 bit over the model's own size, lightness 16 bit; normal 3 x 8 bit, open air 8 bit;
place in the picture 2 x 16 bit from -16 to 16; what it is made of, which part of the model it belongs to, two spare bytes."""
import json, struct, sys, ast, numpy as np
T, W, OUT = sys.argv[1:4]; THINGS = ['shelter', 'sign', 'barrier', 'rag', 'light']; PEOPLE = ['worker', 'suit', 'son', 'mother', 'nurse', 'old', 'father', 'child']; PERSON = 32 # people's stuffs are numbered from here
D = np.dtype([('p', '<i2', 3), ('l', '<i2'), ('n', 'i1', 3), ('a', 'i1'), ('u', '<u2', 2), ('k', 'u1'), ('b', 'u1'), ('s', 'u1', 2)]); assert D.itemsize == 20
head, points, tris, nv, ni = [], [], [], 0, 0
def add(name, P, N, F, K, L, A, U=None, part=None):
    global nv, ni
    size = float(np.abs(P).max()) * 1.0001; q = np.zeros(len(P), D); q['p'] = np.round(P / size * 32767); q['l'] = np.round(np.clip(L, 0, 1) * 32767); q['n'] = np.round(N / np.linalg.norm(N, axis=1, keepdims=True).clip(1e-6) * 127); q['a'] = np.round(np.clip(A, 0, 1) * 127); q['k'] = K
    if U is not None: q['u'] = np.round((np.clip(U, -16, 15.99) + 16) / 32 * 65535)
    if part is not None: q['b'] = part
    lo, hi = P.min(0), P.max(0); head.append(dict(name=name, v=nv, i=ni, t=len(F) * 3, size=round(size, 5), c=[round(float(x), 2) for x in (lo + hi) / 2], r=round(float(np.linalg.norm(hi - lo) / 2), 2), tall=round(float(hi[1]), 2))); points.append(q.tobytes()); tris.append(F.astype('<u4').tobytes()); nv += len(P); ni += len(F) * 3
for w in THINGS:
    d = np.load(f'{T}/{w}.npz'); part = np.zeros(len(d['P']), 'u1'); parts = ast.literal_eval(str(d['parts']))
    for n, (a, c, *_) in parts.items(): part[a:a + c] = {'pole': 1, 'glass': 11, 'lens': 12, 'face': 0, 'fan': 0}.get(n) if n[0] not in 'wh' else int(n[1:]) + (1 if n[0] == 'w' else 7)
    add(w, d['P'], d['N'], d['F'], d['K'], d['L'], d['A'], d['U'], part)
for w in PEOPLE: d = np.load(f'{W}/{w}.npz'); add(w, d['P'], d['N'], d['F'], d['M'] + PERSON, d['L'], d['A'])
h = json.dumps(dict(points=nv, tris=ni, list=head), separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4); open(OUT + '/things.bin', 'wb').write(struct.pack('<I', len(h)) + h + b''.join(points) + b''.join(tris))
print(nv, 'points', ni // 3, 'triangles'); [print(q) for q in head]
