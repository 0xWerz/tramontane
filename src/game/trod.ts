/** Flattened crops. A picture of the 256 m around the car, four cells to the metre, that wraps round as the car moves: 255 where a wheel has been, about half where only the body has passed over. */
import type { Renderer } from '../engine/renderer'; import type { Car } from './car';
const N = 1024, K = 4, M = N - 1, AHEAD = N / 2, NONE = new Uint8Array(N * 200);
export class Trod {
  private a = new Uint8Array(N * N); private cx = NaN; private cz = NaN; private last: number[][] | null = null; private lo = 1e9; private hi = -1e9;
  constructor(private R: Renderer) {}
  private dot(x: number, z: number, r: number, v: number) { const X = x * K, Z = z * K, q = r * K; for (let j = Math.floor(Z - q); j <= Math.ceil(Z + q); j++) for (let i = Math.floor(X - q); i <= Math.ceil(X + q); i++) { const d = Math.hypot(i + .5 - X, j + .5 - Z) / q; if (d >= 1) continue; const c = (j & M) * N + (i & M), w = v * Math.min(1, (1 - d) * 2.4); if (w > this.a[c]) this.a[c] = w; } this.lo = Math.min(this.lo, Math.floor(Z - q)); this.hi = Math.max(this.hi, Math.ceil(Z + q)); }
  /** Cells that have just come into range still hold whatever was there one lap of the map ago, so wipe them. */
  private shift(x: number, z: number) { const X = Math.floor(x * K), Z = Math.floor(z * K); if (Number.isNaN(this.cx) || Math.abs(X - this.cx) > 200 || Math.abs(Z - this.cz) > 200) { this.a.fill(0); this.R.trod(0, 0, N, N, this.a, 0, N); this.last = null; } else { const wipe = (from: number, to: number, col: boolean) => { let i = to > from ? from + AHEAD : to + 1 - AHEAD; const end = i + Math.abs(to - from); while (i < end) { const k = i & M, w = Math.min(end - i, N - k); for (let j = 0; j < N; j++) for (let q = k; q < k + w; q++) this.a[col ? j * N + q : q * N + j] = 0; /* from a block of nothing, tightly packed: one column out of the whole map would send all of it, a megabyte */ if (col) this.R.trod(k, 0, w, N, NONE, 0, w); else this.R.trod(0, k, N, w, NONE, 0, N); i += w; } }; wipe(this.cx, X, true); wipe(this.cz, Z, false); } this.cx = X; this.cz = Z; }
  update(c: Car) {
    this.shift(c.p[0], c.p[2]); const far = c.wheels.some(w => w.grass > .3), R = c.R, at = (a: number, b: number) => [c.p[0] + R[0] * a + R[6] * b, c.p[2] + R[2] * a + R[8] * b]; if (!far) { this.last = null; return; }
    const now = [at(-.7, 1.3), at(.7, 1.3), at(-.7, -1.3), at(.7, -1.3), at(0, 1.7), at(0, .6), at(0, -.6), at(0, -1.7)], was = this.last ?? now; this.lo = 1e9; this.hi = -1e9; const n = Math.max(1, Math.min(24, Math.ceil(Math.hypot(now[4][0] - was[4][0], now[4][1] - was[4][1]) / .2)));
    for (let i = 1; i <= n; i++) now.forEach((q, k) => { const t = i / n, x = was[k][0] + (q[0] - was[k][0]) * t, z = was[k][1] + (q[1] - was[k][1]) * t; if (k < 4) { if (c.wheels[k].load > 100) this.dot(x, z, .42, 255); } else this.dot(x, z, 1.02, 150); }); this.last = now;
    if (this.hi - this.lo >= N) this.R.trod(0, 0, N, N, this.a, 0, N); else for (let z = this.lo; z <= this.hi;) { const r = z & M, h = Math.min(this.hi - z + 1, N - r); this.R.trod(0, r, N, h, this.a, r * N, N); z += h; }
  }
}
