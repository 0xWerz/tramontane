"""The music: two short pieces for an upright piano, cellos, violas and one double bass, put together from single notes that people played (VSCO 2 Community Edition by Versilian Studios, CC0).
usage: uv run --with numpy --with scipy python tools/audio/score.py <folder with the notes> <public/assets/snd>
The notes are the library's own files, renamed: p_C4_mf (upright no. 1), c_ (cello section), v_ (viola section), b_ (solo double bass), all with vibrato, soft (v1) and strong (v3).
One note stands for the light: the A above middle C. In `theme`, on the first page, the lamp is out: the A comes once in every bar, fainter each time, and the last bar waits for it in vain.
In `dawn` it is the first thing there is, and it goes on by itself after everything else has ended."""
import glob, os, re, subprocess, sys, wave, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
D, OUT = sys.argv[1:3]; R = 48000; BEAT = 1.15; rng = np.random.default_rng(9); PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def load(f):
    w = wave.open(f); n, sw, ch, r = w.getnframes(), w.getsampwidth(), w.getnchannels(), w.getframerate(); b = w.readframes(n)
    if sw == 2: x = np.frombuffer(b, '<i2').astype(np.float64) / 32768
    else: a = np.frombuffer(b, 'u1').reshape(-1, 3).astype(np.int32); v = a[:, 0] | a[:, 1] << 8 | a[:, 2] << 16; x = np.where(v & 0x800000, v - 0x1000000, v) / 8388608
    x = x.reshape(-1, ch); x = np.repeat(x, 2, 1) if ch == 1 else x[:, :2]; m = np.abs(x).max(1); on = int(np.argmax(m > m.max() * .05)); return x[max(0, on - int(.012 * r)):], r
def off(x, r, midi):
    """How many cents it is out of tune."""
    s = x[int(.4 * r):int(.4 * r) + 65536].mean(1); s = s * np.hanning(len(s)); N = 1 << 19; F = np.log(np.abs(np.fft.rfft(s, N)) + 1e-9); f0 = 440 * 2 ** ((midi - 69) / 12); c = np.linspace(-35, 35, 71)
    return c[int(np.argmax([sum(F[int(round(f0 * 2 ** (q / 1200) * h * N / r))] / h ** .5 for h in range(1, 6)) for q in c]))]
BANK = {}
for f in glob.glob(D + '/*.wav'):
    k, n, v = os.path.basename(f)[:-4].split('_')[:3]; m = PC[n[0]] + ('s' in n) + 12 * (int(n[-1]) + (1 if k == 'p' else 2)); BANK.setdefault((k, v), {})[m] = f
CACHE = {}
def note(k, v, midi):
    """One recorded note, moved to the pitch wanted from the nearest one there is, and made as loud as all the others."""
    if (k, v, midi) in CACHE: return CACHE[k, v, midi]
    B = BANK[k, v]; at = min(B, key=lambda m: abs(m - midi) + (.1 if m > midi else 0)); x, r = load(B[at]); q = 2 ** ((midi - at - off(x, r, at) / 100) / 12) * r / R; t = np.arange(int((len(x) - 2) / q)) * q; i = t.astype(int); u = (t - i)[:, None]; y = x[i] * (1 - u) + x[i + 1] * u
    e = np.sqrt((y[:int(4 * R)] ** 2).mean() * 2) if k != 'p' else np.abs(y).max() / 2.2; CACHE[k, v, midi] = y / e * .1; return CACHE[k, v, midi]
def soft(x, f): return sosfilt(butter(2, f, fs=R, output='sos'), x, axis=0)
class Piece:
    def __init__(self, seconds): self.dry = np.zeros((int(seconds * R), 2)); self.wet = np.zeros_like(self.dry)
    def put(self, x, t, pan, far):
        i = int(max(0, t) * R); x = x[:len(self.dry) - i]; a = (pan + 1) * np.pi / 4; g = np.array([np.cos(a), np.sin(a)]) * 1.25; self.dry[i:i + len(x)] += x * g * (1 - far * .55); self.wet[i:i + len(x)] += x * g * far
    def piano(self, bar, beat, midi, beats, vel):
        """Played softly: a felt between hammer and string takes the edge off, the more the quieter."""
        n = note('p', 'mf', midi); n = n[:int(min(len(n) / R, beats * BEAT + 2.4) * R)].copy(); r = int(min(1.9, len(n) / R * .5) * R); n[-r:] *= np.cos(np.linspace(0, np.pi / 2, r))[:, None] ** 2; self.put(soft(n, 700 + 3600 * vel) * vel * 1.5, (bar * 4 + beat) * BEAT + rng.normal(0, .012), (midi - 66) / 60, .34)
    def bow(self, k, bar, beat, midi, beats, vel, rise=1.1, fall=1.5, pan=None, strong=0.):
        """Held for as long as wanted: before one bow ends the next has begun."""
        t0, left, first = (bar * 4 + beat) * BEAT, beats * BEAT + fall * .5, True; pan = dict(c=.22, v=-.34, b=.12)[k] if pan is None else pan; vel *= dict(c=1, v=1.15, b=.62)[k]
        while left > 0:
            for v, w in (('v1', 1 - strong), ('v3', strong)):
                if w <= 0 or (k, v) not in BANK: continue
                n = note(k, v, midi); L = min(len(n) / R - .3, 6.2, left + (1.2 if left > 6.2 else 0)); n = n[:int(L * R)].copy(); a, z = int((rise if first else 1.2) * R), int((1.2 if left > L else fall) * R); a = min(a, len(n) // 2); z = min(z, len(n) // 2); n[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None] ** 1.5; n[-z:] *= np.cos(np.linspace(0, np.pi / 2, z))[:, None] ** 1.5; self.put(n * vel * w, t0 + rng.normal(0, .02), pan, .5)
            t0 += L - 1.2; left -= L - 1.2 if left > L else left; first = False
    def finish(self, name, quiet):
        """The room: a hall of stone and wood, three seconds long, its treble gone sooner than its bass."""
        n = int(3.6 * R); t = np.arange(n) / R; h = rng.standard_normal((n, 2)); room = np.zeros((n, 2))
        for lo, hi, long in ((60, 250, 3.3), (250, 1000, 3.0), (1000, 3000, 2.1), (3000, 9000, 1.1)): room += sosfilt(butter(2, [lo, hi], 'band', fs=R, output='sos'), h, axis=0) * np.exp(-6.9 * t / long)[:, None]
        room *= np.clip(t / .035, 0, 1)[:, None] ** .7; room /= np.sqrt((room ** 2).sum(0)); wet = np.stack([fftconvolve(self.wet[:, c], room[:, c])[:len(self.dry)] for c in (0, 1)], 1); x = self.dry + wet * 1.15; x = sosfilt(butter(2, 32, 'high', fs=R, output='sos'), x, axis=0)
        x /= (np.sqrt((x ** 2).mean(0)) / np.sqrt((x ** 2).mean())) ** .8; x *= 10 ** (quiet / 20) / np.sqrt((x[np.abs(x).max(1) > .004] ** 2).mean()); top = np.abs(x).max(); x = np.where(np.abs(x) > .7, np.sign(x) * (.7 + .25 * np.tanh((np.abs(x) - .7) / .25)), x); z = int(4 * R); x[-z:] *= np.cos(np.linspace(0, np.pi / 2, z))[:, None] ** 2
        f = f'/tmp/{name}.wav' if len(sys.argv) < 4 else f'{sys.argv[3]}/{name}.wav'; w = wave.open(f, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-c:a', 'libmp3lame', '-b:a', '144k', f'{OUT}/{name}.mp3'], check=True); print(name, round(len(x) / R, 1), 's, loudest', round(float(top), 2))
A = 69
def theme():
    p = Piece(21 * 4 * BEAT + 5); chords = [(38, 45, 53), (34, 41, 50), (33, 41, 48), (36, 43, 52), (38, 45, 53), (31, 38, 46), (34, 41, 50), (33, 40, 50)]
    for b, c in enumerate(chords):
        for i, m in enumerate(c): p.piano(b + 1, i, m, 4 - i, [.40, .24, .22][i])
    p.piano(8, 2, 49, 2, .24); p.piano(0, 0, 38, 4, .30); p.piano(0, 2, A, 2, .42)
    for b, q, m, l, v in [(1, 1, A, 1, .40), (1, 2, 74, 1, .46), (1, 3, 72, 1, .40), (2, 0, A, 2, .44), (2, 2, 65, 1, .34), (2, 3, 67, 1, .36), (3, 0, A, 3, .42), (3, 3, 72, 1, .36), (4, 0, 67, 4, .38), (5, 1, A, 1, .42), (5, 2, 74, 1, .48), (5, 3, 76, 1, .46), (6, 0, 77, 2, .54), (6, 2, 74, 1, .44), (6, 3, 70, 1, .38), (7, 0, A, 2, .42), (7, 2, 67, 1, .34), (7, 3, 65, 1, .32), (8, 0, 64, 4, .36), (9, 0, 62, 4, .32), (9, 0, 38, 4, .36), (9, 1, 45, 3, .20)]: p.piano(b, q, m, l, v)
    for b, low, a, c in [(5, 38, 50, 57), (6, 31, 46, 58), (7, 34, 46, 53), (8, 33, 45, 52)]: p.bow('b', b, 0, low, 4, .26); p.bow('c', b, 0, a, 4, .24, rise=1.8 if b == 5 else 1.1); p.bow('v', b, 0, c, 4, .18, rise=2.2 if b == 5 else 1.1)
    p.bow('c', 9, 0, 50, 6, .26, fall=3); p.bow('b', 9, 0, 38, 6, .26, fall=3)
    # the cellos take the tune, and the light goes on by itself, fainter every time round
    under = [(38, 53, 57), (34, 50, 58), (41, 53, 60), (36, 52, 55), (31, 46, 55), (34, 50, 53), (33, 45, 52)]
    for i, (low, a, c) in enumerate(under):
        b = 11 + i; p.bow('b', b, 0, low, 4, .28); p.bow('v', b, 0, a if a > 47 else a + 12, 4, .16); p.bow('v', b, 0, c, 4, .15, pan=-.5); p.piano(b, 2, A, 2, .36 * .80 ** i); p.piano(b, 0, low if low > 30 else low + 12, 4, .22)
    for b, q, m, l, v in [(11, 0, 57, 2, .40), (11, 2, 62, 2, .44), (12, 0, 65, 3, .50), (12, 3, 64, 1, .42), (13, 0, 60, 4, .42), (14, 0, 64, 2, .46), (14, 2, 62, 2, .42), (15, 0, 62, 3, .42), (15, 3, 60, 1, .36), (16, 0, 58, 2, .38), (16, 2, 57, 2, .34), (17, 0, 57, 4, .30)]: p.bow('c', b, q, m, l, v, rise=.45, fall=.9, strong=.25)
    p.bow('c', 18, 0, 50, 7, .28, rise=.8, fall=4); p.bow('b', 18, 0, 38, 7, .28, fall=4); p.piano(18, 0, 38, 4, .30); p.piano(18, 0, 50, 4, .20); p.finish('theme', -25)
def dawn():
    p = Piece(16 * 4 * BEAT + 5)
    p.bow('v', 0, 0, A, 9, .30, rise=4.2, fall=3); p.bow('c', 0, 1, 57, 7, .22, rise=4, fall=3); p.piano(0, 2, A, 4, .46)
    low = {1: (38, 50, 65), 2: (34, 46, 62), 3: (31, 46, 62), 4: (36, 48, 64), 5: (41, 53, 60), 6: (40, 48, 60), 7: (38, 50, 57), 8: (34, 46, 62), 9: (33, 53, 60), 10: (34, 50, 65), 11: (36, 48, 67), 12: (29, 53, 60)}
    for b, (l, a, c) in low.items():
        k = [0, .5, .6, .7, .85, 1, .92, .92, .9, 1.05, 1.15, 1.1, .9][b]; e = 9 if b == 12 else 4; f = 5 if b == 12 else 1.5
        p.bow('b', b, 0, l if l > 29 else 41, e, .32 * k, fall=f); p.bow('c', b, 0, a, e, .28 * k, fall=f, strong=.15 if b in (9, 10, 11) else 0); p.bow('v', b, 0, c, e, .22 * k, fall=f); p.piano(b, 0, l if l > 29 else 41, 4, .30 * k + .08); p.piano(b, 1, a, 3, .22 * k + .06)
    for b in (1, 2, 3, 4): p.piano(b, 2, A if b < 4 else 67, 2, .36 + .04 * b)
    for b, q, m, l, v in [(5, 0, A, 1, .50), (5, 1, 72, 1, .50), (5, 2, 77, 2, .60), (6, 0, 76, 2, .56), (6, 2, 72, 1, .46), (6, 3, 74, 1, .48), (7, 0, 74, 2, .52), (7, 2, A, 1, .42), (7, 3, 72, 1, .44), (8, 0, 70, 2, .48), (8, 2, A, 1, .42), (8, 3, 67, 1, .40), (9, 0, A, 1, .50), (9, 1, 72, 1, .52), (9, 2, 77, 2, .62), (10, 0, 79, 2, .66), (10, 2, 77, 1, .56), (10, 3, 74, 1, .50), (11, 0, 77, 2, .58), (11, 2, 76, 2, .54), (12, 0, 77, 4, .52), (12, 0, 72, 4, .36), (12, 2, A, 2, .42), (13, 2, A, 3, .38), (14, 2, A, 4, .32)]: p.piano(b, q, m, l, v)
    for b, q, m, l, v in [(9, 0, 57, 1, .22), (9, 1, 60, 1, .24), (9, 2, 65, 2, .32), (10, 0, 67, 2, .36), (10, 2, 65, 1, .30), (10, 3, 62, 1, .28), (11, 0, 65, 2, .32), (11, 2, 64, 2, .30)]: p.bow('c', b, q, m, l, v, rise=.4, fall=.9, pan=.1, strong=.3)
    p.finish('dawn', -24)
theme(); dawn()
