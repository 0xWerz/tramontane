"""Finds how usable each engine recording is: length, steadiness of pitch, and the firing frequency over time."""
import subprocess, glob, os, numpy as np
SR = 24000
for p in sorted(glob.glob("art/source/audio/*.ogg")):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32); n = len(x); w = SR // 4; f0 = []
    for i in range(0, n - w, w):
        s = x[i:i + w] * np.hanning(w); a = np.fft.irfft(np.abs(np.fft.rfft(s, 2 * w)) ** 2)[:w]; a /= a[0] + 1e-12; lo, hi = SR // 420, SR // 28; k = lo + np.argmax(a[lo:hi]); f0.append(SR / k if a[k] > .32 else 0)
    f0 = np.array(f0); v = f0[f0 > 0]; S = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2; f = np.fft.rfftfreq(n, 1 / SR); T = S.sum() + 1e-12
    print(f"{os.path.basename(p)[:-4]:14}{n / SR:6.1f}s rms {20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9):6.1f} peak {np.abs(x).max():.2f} tonal {len(v) / max(len(f0), 1) * 100:3.0f}%  <200 {S[f < 200].sum() / T * 100:3.0f}%  2-5k {S[(f > 2000) & (f < 5000)].sum() / T * 100:3.0f}%  pitch " + " ".join(f"{q:.0f}" for q in f0[:: max(1, len(f0) // 26)][:26]))
