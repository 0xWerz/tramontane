# Removes the tall trees and the gate from the sky photo. The gap is filled with the wooded hill from the opposite side, flipped, matched in brightness along both edges,
# and lifted at its left edge so that its ridge meets the real one. The same cut is used by horizon.py, through patch().
# usage: uv run --with opencv-python-headless --with numpy tools/fix-sky.py
import cv2, numpy as np
U0, U1, SOFT = .1235, .338, .016
def ridge(a, c, w=10): # row where blue sky gives way to green hill, in a strip of columns
    H, W = a.shape[:2]; s = np.take(a, np.arange(c - w, c + w) % W, axis=1).mean(1); lo, hi = int(.40 * H), int(.50 * H); d = (s[lo:hi, 0] < s[lo:hi, 1] * 1.02); k = np.convolve(d, np.ones(6), 'valid') >= 6; return lo + int(np.argmax(k))
def patch(a, lift, left=.0035): # a: any picture of the full circle (or a band of it). lift: how far to raise the left edge, in rows of a. Returns a with the patch laid in
    H, W = a.shape[:2]; x = np.arange(int(U0 * W), int(U1 * W)); src = (W - 1 - (x - x[0])) % W; p = a[:, src]; t = np.clip((x - x[0]) / (.060 * W), 0, 1); dy = lift * (1 - t * t * (3 - 2 * t)); p = cv2.remap(p.astype(np.float32), np.tile(np.arange(len(x), dtype=np.float32), (H, 1)), (np.arange(H, dtype=np.float32)[:, None] + dy[None].astype(np.float32)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); p = p if a.ndim == 2 or p.ndim == 3 else p[..., None]; return x, src, p
def weights(x, W, left=.0035): k = np.arange(len(x)); w = np.minimum(np.clip(k / (left * W), 0, 1), np.clip((len(x) - 1 - k) / (SOFT * W), 0, 1)); return (w * w * (3 - 2 * w)).astype(np.float32)
def lift_of(a): H, W = a.shape[:2]; return (ridge(a, (W - 1) % W, 10) - ridge(a, int(U0 * W), 10)) / H
if __name__ == '__main__':
    a = cv2.imread('art/source/sky-original.hdr', cv2.IMREAD_UNCHANGED).astype(np.float32); H, W = a.shape[:2]; L0 = lift_of(a); print('ridge is', round(L0 * H, 1), 'rows apart at the left edge'); x, src, p = patch(a, L0 * H)
    row = lambda q, c: np.take(q, np.arange(c - 14, c + 15) % q.shape[1], axis=1).mean(1)
    def ratio(A, B): # matched on clear sky only, then held steady down to the ground, so clouds and hills cannot streak it
        r = cv2.GaussianBlur((A / B)[:, None, :], (1, 301), 60)[:, 0]; k = int(.345 * H); r[k:] = r[k]; return np.clip(r, .5, 2)
    L = ratio(row(a, x[0]), p[:, :29].mean(1)); R = ratio(row(a, x[-1]), p[:, -29:].mean(1)); t = np.linspace(0, 1, len(x))[None, :, None]; t = t * t * (3 - 2 * t); p = p * (L[:, None] * (1 - t) + R[:, None] * t); w = weights(x, W)[None, :, None]; a[:, x] = a[:, x] * (1 - w) + p * w
    cv2.imwrite('public/assets/sky.hdr', a); cv2.imwrite('art/site/sky.png', np.clip(cv2.resize(a[int(.19 * H):int(.61 * H)], (2000, 420), interpolation=cv2.INTER_AREA) ** (1 / 2.2) * 255, 0, 255).astype(np.uint8))
