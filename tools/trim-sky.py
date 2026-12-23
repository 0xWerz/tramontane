# Makes the game's public/assets/sky.hdr from the full photograph. The sky itself is worked out by the game (sky.wgsl): of the photograph only the land is used, and nothing above 21 degrees is ever looked at.
# What stays exactly as it was: everything from 21 degrees above the horizon to 17 below. Above that each row becomes one colour, its own average; below it, ground that is only ever seen in reflections half that sharp, 4 x 4 points become one.
# usage: uv run tools/trim-sky.py <full.hdr> <out.hdr>
# /// script
# dependencies = ["numpy"]
# ///
import sys, numpy as np
b = open(sys.argv[1], 'rb').read(); p = b.index(b'\n\n') + 2; e = b.index(b'\n', p); _, H, _, W = b[p:e].split(); H, W = int(H), int(W); p = e + 1; im = np.zeros((H, 4, W), np.uint8)
for y in range(H):
    p += 4
    for c in range(4):
        x = 0
        while x < W:
            k = b[p]; p += 1
            if k > 128: im[y, c, x:x + k - 128] = b[p]; x += k - 128; p += 1
            else: im[y, c, x:x + k] = np.frombuffer(b, np.uint8, k, p); x += k; p += k
light = lambda q: q[:, :3].astype(float) * np.exp2(q[:, 3:].astype(float) - 136)
def rgbe(v): # (..., 3, n) to (..., 4, n)
    m = v.max(-2, keepdims=True); ex = np.where(m > 1e-32, np.floor(np.log2(np.maximum(m, 1e-32))) + 1, -128); return np.where(m > 1e-32, np.concatenate([np.clip(np.floor(v * np.exp2(8 - ex) + .5), 0, 255), np.broadcast_to(ex + 128, m.shape)], -2), 0).astype(np.uint8)
top, low = int((90 - 21) / 180 * H), int((90 + 17) / 180 * H) // 4 * 4
im[:top] = rgbe(np.minimum(light(im[:top]), 8).mean(-1, keepdims=True)); g = light(im[low:]); g = g.reshape((H - low) // 4, 4, 3, W // 4, 4).mean((1, 4)); im[low:] = np.repeat(np.repeat(rgbe(g), 4, 0), 4, 2)
def rle(r):
    o, x = bytearray(), 0; cut = np.flatnonzero(np.diff(r)) + 1; st = np.concatenate([[0], cut]); ln = np.diff(np.concatenate([st, [W]])); lit = bytearray()
    def flush():
        for i in range(0, len(lit), 128): o.append(len(lit[i:i + 128])); o.extend(lit[i:i + 128])
        lit.clear()
    for s, n in zip(st, ln):
        v = int(r[s])
        if n < 4: lit.extend([v] * n); continue
        flush()
        while n: k = min(n, 127); o += bytes([128 + k, v]); n -= k
    flush(); return bytes(o)
out = bytearray(b[:e + 1])
for y in range(H): out += bytes([2, 2, W >> 8, W & 255]) + b''.join(rle(im[y, c]) for c in range(4))
open(sys.argv[2], 'wb').write(out); print(f'{len(b) / 1e6:.1f} -> {len(out) / 1e6:.1f} MB; rows {top} to {low} untouched')
