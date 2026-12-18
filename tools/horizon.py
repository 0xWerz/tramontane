# The sky photo in the game is 4K for the whole circle, far less than a screen shows of it. This takes the missing detail from the 16K original, for the band around the horizon only,
# and stores it as a grey picture of "how much lighter or darker than the soft version". Multiplied back in, it sharpens the hills without touching brightness or colour.
# usage: OPENCV_IO_MAX_IMAGE_PIXELS=200000000 uv run --with opencv-python-headless --with numpy tools/horizon.py SKY_16K.hdr
import sys, cv2, numpy as np
lum = lambda a: a @ np.array([.0722, .7152, .2126], np.float32)  # cv2 gives blue, green, red
lo = cv2.imread('art/source/sky-original.hdr', cv2.IMREAD_UNCHANGED).astype(np.float32); hi = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED).astype(np.float32); HH, HW = hi.shape[:2]; print('original', HW, 'x', HH)
TOP, BOT = .405, .530  # share of the picture height: about 17 degrees above the horizon to 5 below
y0, y1 = int(TOP * HH), int(BOT * HH); h = lum(hi[y0:y1]); del hi; H, W = lo.shape[:2]
# the soft version, sampled exactly as the game samples it
xs = ((np.arange(HW) + .5) / HW * W - .5).astype(np.float32); ys = ((np.arange(y0, y1) + .5) / HH * H - .5).astype(np.float32); L = lum(lo); Lp = np.concatenate([L[:, -2:], L, L[:, :2]], 1); s = cv2.remap(Lp, np.tile(xs + 2, (len(ys), 1)), np.tile(ys[:, None], (1, HW)), cv2.INTER_LINEAR)
r = np.log2(np.clip(h, 1e-4, None) / np.clip(s, 1e-4, None)); r -= cv2.GaussianBlur(r, (0, 0), 24)  # only fine detail, never overall brightness
# the same patch that fix-sky.py put over the tall trees: copy the detail from where that picture came from, lifted the same way
import importlib.util, pathlib; m = importlib.util.spec_from_file_location('fix', pathlib.Path(__file__).with_name('fix-sky.py')); fix = importlib.util.module_from_spec(m); m.loader.exec_module(fix)
x, _, p = fix.patch(r, fix.lift_of(lo) * HH); w = fix.weights(x, HW)[None]; r[:, x] = r[:, x] * (1 - w) + p.reshape(len(r), len(x)) * w
e = np.clip(np.minimum(np.arange(len(r)), len(r) - 1 - np.arange(len(r))) / 90., 0, 1)[:, None]; r *= e  # fades out at the top and bottom of the band
g = np.clip(r * .5 + .5, 0, 1); print('detail: typical', float(np.abs(r).mean().round(3)), 'stops, clipped', float((np.abs(r) > 1).mean().round(5)))
half = HW // 2; pad = 8; rows = len(r); out = np.zeros((rows * 2 + pad * 2, half), np.float32) + .5; out[:rows] = g[:, :half]; out[rows + pad * 2:] = g[:, half:]; cv2.imwrite('public/assets/horizon.jpg', (out * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 82]); print('saved', out.shape[1], 'x', out.shape[0], '| top', y0 / HH, 'bottom', y1 / HH, 'rows', rows)
