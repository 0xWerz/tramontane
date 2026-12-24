import { asset } from './assets';
/**
 * The car as its driver sees it, for every graphics mode but Maximum: only the triangles that can be seen at all from inside the cabin or from the bonnet camera (tools/inner.mjs finds them), and of those only the ones the camera is turned towards. The picture is the same, dot for dot.
 * Only for a car in one piece, with everything shut.
 */
interface Block { from: number; to: number; x: number; y: number; z: number; r: number }
interface Set3 { I: Uint32Array; /** Blocks of the body, in the car's own space. */ still: Block[]; /** What moves by itself, a block for each bone, in the space of that bone. */ loose: (Block & { bone: number })[] }
/** The same places as in tools/inner.mjs, a finger's width smaller. */
const LO = [-.59, .73, -.71], HI = [.59, 1.12, .33], BONNET = [0, 1.16, .62], BLOCK = 64 * 3;
/** How far the camera may turn (as the sine of the angle) and move (metres) before the list is made again, and how much wider it is made for that. */
const TURN = .06, MOVE = .03;
export class Inner {
  private sets: (Set3 | null)[] = [null, null]; private was = new Float32Array(12); private last = -1; readonly out: Uint32Array<ArrayBuffer>; /** How many indices are in the list. */ count = 0;
  static async load(id: string, car: ArrayBuffer, at: number, h: { vertices: number; seen: number; parts: { bone: number }[] }) {
    const q = await fetch(asset(`inner/${id}.bin`)); if (!q.ok) return null; const file = await q.arrayBuffer(), of = new Uint32Array(file, 0, 2); if (of[0] !== h.vertices || of[1] !== h.seen) return null; /* made from another version of the car */
    return new Inner(new Uint8Array(await new Response(new Blob([new Uint8Array(file, 8)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), car, at, h); }
  constructor(bits: Uint8Array, car: ArrayBuffer, at: number, h: { vertices: number; seen: number; parts: { bone: number }[] }) {
    const I = new Uint32Array(car.slice(at + h.vertices * 28, at + h.vertices * 28 + h.seen * 4)), T = h.seen / 3, V = new DataView(car, at), row = T + 7 >> 3, shut = new Set([0, ...h.parts.map(p => p.bone)].filter(b => !(b >= 1 && b <= 9))), bone = (t: number) => V.getUint8(I[t * 3] * 28 + 20);
    const ball = (L: Uint32Array, from: number, to: number): Block => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = from; i < to; i++) for (let k = 0; k < 3; k++) { const v = V.getFloat32(L[i] * 28 + k * 4, true); if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } return { from, to, x: (lo[0] + hi[0]) / 2, y: (lo[1] + hi[1]) / 2, z: (lo[2] + hi[2]) / 2, r: Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2 }; };
    let most = 0; for (let s = 0; s < 2; s++) { const body: number[] = [], loose = new Map<number, number[]>(); for (let t = 0; t < T; t++) { if (!(bits[s * row + (t >> 3)] >> (t & 7) & 1)) continue; const b = bone(t); if (shut.has(b)) body.push(t); else { const l = loose.get(b); if (l) l.push(t); else loose.set(b, [t]); } }
      const L = new Uint32Array((body.length + [...loose.values()].reduce((a, l) => a + l.length, 0)) * 3); let n = 0; const put = (l: number[]) => { const from = n; for (const t of l) { L[n++] = I[t * 3]; L[n++] = I[t * 3 + 1]; L[n++] = I[t * 3 + 2]; } return from; }; put(body); const still: Block[] = []; for (let i = 0; i < body.length * 3; i += BLOCK) still.push(ball(L, i, Math.min(i + BLOCK, body.length * 3)));
      const parts = [...loose].map(([b, l]) => { const from = put(l); return { bone: b, ...ball(L, from, n) }; }); this.sets[s] = { I: L, still, loose: parts }; most = Math.max(most, L.length); }
    this.out = new Uint32Array(most); }
  /** `eye`, `to`, `up`: the camera in the car's own space, `wide`, `tall`: how far it sees to the side and up, one metre away. `bones`: where each bone stands in the world, `inv` the way from there into the car. Returns the new list, null when the last one still holds, false when the camera is somewhere this does not work. */
  look(eye: ArrayLike<number>, to: ArrayLike<number>, up: ArrayLike<number>, wide: number, tall: number, bones: ArrayLike<number>, inv: ArrayLike<number>): Uint32Array<ArrayBuffer> | null | false {
    const inside = LO.every((l, k) => eye[k] > l && eye[k] < HI[k]), s = inside ? 0 : Math.hypot(eye[0] - BONNET[0], eye[1] - BONNET[1], eye[2] - BONNET[2]) < .05 ? 1 : -1, S = this.sets[s]; if (!S) return false;
    const w = this.was, d = (o: number, a: ArrayLike<number>) => Math.hypot(a[0] - w[o], a[1] - w[o + 1], a[2] - w[o + 2]); if (s === this.last && d(0, eye) < MOVE && d(3, to) < TURN && d(6, up) < TURN && Math.abs(wide - w[9]) < .02 && Math.abs(tall - w[10]) < .02) return null;
    this.last = s; w.set(eye, 0); w.set(to, 3); w.set(up, 6); w[9] = wide; w[10] = tall; const [ex, ey, ez] = [eye[0], eye[1], eye[2]], R = [to[1] * up[2] - to[2] * up[1], to[2] * up[0] - to[0] * up[2], to[0] * up[1] - to[1] * up[0]], a = wide + .02, b = tall + .02, la = Math.hypot(1, a), lb = Math.hypot(1, b), slack = TURN * 2.3;
    const seen = (x: number, y: number, z: number, r: number) => { x -= ex; y -= ey; z -= ez; const far = Math.hypot(x, y, z), g = r + MOVE + far * slack, f = x * to[0] + y * to[1] + z * to[2], q = Math.abs(x * R[0] + y * R[1] + z * R[2]), u = Math.abs(x * up[0] + y * up[1] + z * up[2]); return f > -g && q - f * a < g * la && u - f * b < g * lb; };
    let n = 0; const O = this.out, add = (q: Block) => { O.set(S.I.subarray(q.from, q.to), n); n += q.to - q.from; }; for (const q of S.still) if (seen(q.x, q.y, q.z, q.r)) add(q);
    for (const q of S.loose) { /* anywhere it may have moved to by the time the list is made again */ const o = q.bone * 16, p = [0, 1, 2].map(k => bones[o + k] * q.x + bones[o + 4 + k] * q.y + bones[o + 8 + k] * q.z + bones[o + 12 + k]), c = [0, 1, 2].map(k => inv[k] * p[0] + inv[4 + k] * p[1] + inv[8 + k] * p[2] + inv[12 + k]); if (seen(c[0], c[1], c[2], q.r + .35)) add(q); }
    this.count = n; return O.subarray(0, n); }
  /** Something else was drawn from its buffer. */ forget() { this.last = -1; }
}
