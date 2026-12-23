"""Packs the Mistral's pictures for the browser: for each kind of surface one picture of its colour and one of its shape (red and green: which way it leans, blue: how rough it is). usage: car-skins.py <folder with mis_*.png> <public/assets/car>"""
import sys, numpy as np
from PIL import Image
S, O = sys.argv[1:3]; at = lambda n, mode='RGB', size=(1024, 1024): Image.open(f'{S}/mis_{n}.png').convert(mode).resize(size, Image.LANCZOS); n = 4
for k in ('int', 'pl1', 'pl2', 'helm', 'trim', 'belt'):
    at(k + '_c').save(f'{O}/{n}.webp', quality=88, method=6); N, R = np.array(at(k + '_n')), np.array(at(k + '_r')); N[..., 2] = R[..., 1]; Image.fromarray(N).save(f'{O}/{n + 1}.webp', quality=92, method=6); print(k, n, 'rough', R[..., 1].mean().round(), 'metal', R[..., 2].mean().round(), 'shade', R[..., 0].mean().round()); n += 2
# the tyre's wall says the same thing twice on its way round, so half of it is enough: 2048 wide, laid in two rows with a margin above and below each
N, R = np.array(Image.open(f'{S}/mis_side_n.png').convert('RGB'))[:, :2048], np.array(Image.open(f'{S}/mis_side_r.png').convert('RGB'))[:, :2048]; N[..., 2] = R[..., 0]; o = np.zeros((1024, 1024, 3), np.uint8)
for r in range(2): q = np.array(Image.fromarray(N[:, r * 1024:(r + 1) * 1024]).resize((1024, 448), Image.BICUBIC)); o[r * 512:(r + 1) * 512] = np.concatenate([np.repeat(q[:1], 32, 0), q, np.repeat(q[-1:], 32, 0)])
Image.fromarray(o).save(f'{O}/{n}.webp', quality=94, method=6); print('side', n)
