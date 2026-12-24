/** The windscreen and its wipers. tools/finish.py measured the glass of every car and wrote it into the car's file: a flat sheet, and how far the real pane stands off it, because glass is bowed both ways. */
export interface Pane { at: number[]; n: number[]; /** Height off the sheet: c + x² + y + y² + x²y, metres; x to the left, y up along the glass. */ bow: number[]; low: number; top: number; /** Half its width at the bottom, half way up and at the top. */ wide: number[] }
interface Wiper { bone: number; hub: number[]; /** The middle of its blade as it lies parked. */ mid: number[]; /** From the hub to the two ends of the blade. */ r: number[]; /** The ends of its blade, where that does not lie in line with its arm. */ ends?: number[][]; /** How far it turns, in radians; below zero where it goes the other way. */ turn?: number }
type V = number[]; const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a: V, b: V) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a: V, b: V) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a: V) => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; };
/** How far the Z's blades turn, nearly upright at the end of its way: along the pillar for the driver's, a little past the middle for the other. */ const TURN = [1.50, 1.38];
export class Wipers {
  private e: V; private list: { w: Wiper; x: number; y: number; from: number; turn: number; r: number; off: number; was: V[]; /** Which way the blade lies when parked, and how far its line passes from the hub. */ lie: number; past: number }[] = [];
  constructor(readonly pane: Pane, wipers: Wiper[] = []) {
    this.e = [0, pane.n[2], -pane.n[1]]; wipers.forEach((w, i) => { const [x, y] = this.flat(w.hub), [mx, my, mh] = this.flat(w.mid), from = Math.atan2(my - y, mx - x), r = Math.hypot(mx - x, my - y), [a, b] = (w.ends ?? [w.hub, w.mid]).map(q => this.flat(q)), l = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / l, uy = (b[1] - a[1]) / l; this.list.push({ w, x, y, from, turn: w.turn ?? TURN[i], r, off: mh - this.rise(mx, my), was: [], lie: Math.atan2(uy, ux), past: (a[1] - y) * ux - (a[0] - x) * uy }); }); for (const q of this.list) q.was = this.frame(q, 0);
  }
  private flat(p: V) { const d = sub(p, this.pane.at); return [d[0], dot(d, this.e), dot(d, this.pane.n)]; }
  private rise(x: number, y: number) { const b = this.pane.bow, q = x * x; return b[0] + b[1] * q + b[2] * y + b[3] * y * y + b[4] * q * y; }
  /** Which way the arm points, across it, and away from the glass, at this angle: it has a spring at its root and a hinge at its end, so that the blade keeps to the bow of the glass. */
  private frame(q: Wipers['list'][0], turned: number): V[] {
    const a = q.from + turned, x = q.x + Math.cos(a) * q.r, y = q.y + Math.sin(a) * q.r, h = this.rise(x, y) + q.off, { at, n, bow: b } = this.pane, e = this.e, dx = 2 * x * (b[1] + b[4] * y), dy = b[2] + 2 * b[3] * y + b[4] * x * x, p = [0, 1, 2].map(k => at[k] + (k ? 0 : x) + e[k] * y + n[k] * h), up = [n[0] - dx - e[0] * dy, n[1] - e[1] * dy, n[2] - e[2] * dy];
    const f = unit(sub(p, q.w.hub)), k = dot(up, f), z = unit(up.map((v, i) => v - f[i] * k)); return [f, cross(z, f), z];
  }
  /** Lays both wipers where they are, `p` of the way through a stroke there and back, into the bones of a car whose body stands at `body`. */
  pose(b: Float32Array, body: ArrayLike<number>, p: number) {
    for (const q of this.list) { const o = q.w.bone * 16, now = this.frame(q, q.turn * (1 - Math.cos(2 * Math.PI * p)) / 2), h = q.w.hub, R = [0, 1, 2].map(c => [0, 1, 2].map(r => now[0][r] * q.was[0][c] + now[1][r] * q.was[1][c] + now[2][r] * q.was[2][c])), t = [0, 1, 2].map(r => h[r] - R[0][r] * h[0] - R[1][r] * h[1] - R[2][r] * h[2]);
      [...R, t].forEach((v, c) => { for (let r = 0; r < 4; r++) b[o + c * 4 + r] = body[r] * v[0] + body[4 + r] * v[1] + body[8 + r] * v[2] + (c === 3 ? body[12 + r] : 0); }); }
  }
  /** The same glass and the same strokes for the shader that puts the rain and the dust on it (post.wgsl). A car with a single wiper has it written in twice. */
  words() {
    const f = (v: number) => v.toFixed(5), { at, n, bow: b, low, top, wide } = this.pane, l = [this.list[0], this.list.at(-1)!], W = l.map(q => [q.x, q.y, q.lie, q.turn]), r = [0, 1].map(k => l.reduce((s, q) => s + q.w.r[k], 0) / 2);
    return `const PANE = vec3f(${at.map(f).join(', ')});\nconst PANE_N = vec3f(${n.map(f).join(', ')});\nconst PANE_E = vec3f(${this.e.map(f).join(', ')});\nconst BOW = vec4f(${b.slice(1).map(f).join(', ')});\nconst PANE_Y = vec2f(${[low, top].map(f).join(', ')});\nconst PANE_X = vec3f(${wide.map(f).join(', ')});\nconst BOW0 = ${f(b[0])};\nconst WIPE0 = vec4f(${W[0].map(f).join(', ')});\nconst WIPE1 = vec4f(${W[1].map(f).join(', ')});\nconst WIPE_R = vec2f(${r.map(f).join(', ')});\nconst WIPE_C = vec2f(${l.map(q => f(q.past)).join(', ')});\n`;
  }
}
