/** A living face: it blinks, its eyes jump from one thing to the next ahead of the head, the lids follow the eyes, the brows answer what is said, and the lips make the shapes of the words that are heard.
 * Each movement is a list of points of the head and how far each goes; they are added up here, only for the head, and only while somebody is close enough to see it. */
import * as m from '../engine/math';
export interface FaceHead { vertices: number; indices: number; moved: number; /** name, how many points, and the size of one step for places and for normals */ face: [string, number, number, number][] }
/** For each recorded line, the shapes its sounds are made with: when, which, how strongly. */
export type Lips = Record<string, [number, string, number][]>;
const SPAN = .05;
export class Face {
  /** For the drawing: each point's own movement (three 16-bit parts of 5 cm and one spare, then its normal's in three 8-bit parts of 2, and one spare). */ readonly out: ArrayBuffer; stale = true; private i16: Int16Array; private i8: Int8Array; private sum: Float32Array; private list: { at: number; n: number; p: number; q: number }[] = []; private id: Record<string, number> = {}; private w: Float32Array; private had: Float32Array; private u16: Uint16Array; private s8: Int8Array; private base: number;
  /** How far the eyes are turned in the head: to the left, and down. */ readonly gaze = [0, 0]; private aim = [0, 0]; private jump = 0; private blink = 1; private rest = 2; private t = Math.random() * 20; private mood: Record<string, number> = {};
  constructor(head: FaceHead, buf: ArrayBuffer, at: number) { this.base = at + head.vertices * 32 + head.indices * 4; let o = 0; for (const [name, n, p, q] of head.face) { this.id[name] = this.list.length; this.list.push({ at: o, n, p, q }); o += n * 8; } const own = buf.slice(this.base, this.base + o); this.u16 = new Uint16Array(own); this.s8 = new Int8Array(own); this.w = new Float32Array(this.list.length); this.had = new Float32Array(this.list.length); this.sum = new Float32Array(head.moved * 6); this.out = new ArrayBuffer(head.vertices * 12); this.i16 = new Int16Array(this.out); this.i8 = new Int8Array(this.out); }
  /** In the middle of a blink, which must not be left half done. */ get busy() { return this.blink < 1; }
  /** One picture further. `want` is where they look, away from where the head points (left, down); `say` the shapes of the line they speak and how long they have been speaking. */
  act(dt: number, want: number[], say: { lips: [number, string, number][]; t: number } | null, feel: { fear: number; worn: number }) {
    this.t += dt; const { w, id, gaze: G, aim: A } = this, set = (k: string, v: number) => { if (id[k] !== undefined) w[id[k]] += v; }; w.fill(0);
    // the eyes rest on something, then jump; a jump takes a twentieth of a second, and a large one often brings a blink
    this.jump -= dt; want = [m.clamp(want[0], -.52, .52), m.clamp(want[1], -.26, .30)]; const off = Math.hypot(want[0] - A[0], want[1] - A[1]); if (this.jump < 0 || off > .16) { if (off > .3 && this.blink >= 1 && this.rest < 4) { this.blink = 0; this.rest = 2.5 + Math.random() * 3; } A[0] = m.clamp(want[0] + (Math.random() - .5) * .10, -.58, .58); A[1] = m.clamp(want[1] + (Math.random() - .5) * .05, -.3, .36); this.jump = .35 + Math.random() * 1.5; } const k = m.damp(55, dt); G[0] += (A[0] - G[0]) * k; G[1] += (A[1] - G[1]) * k;
    this.rest -= dt; if (this.rest < 0) { this.rest = 1.8 + Math.random() * 4.2; if (this.blink >= 1) this.blink = Math.random() < .12 ? -.9 : 0; } if (this.blink < 1) this.blink += dt / .27; const b = this.blink < 0 ? this.blink + .9 : this.blink, shut = b >= 1 ? 0 : b < .24 ? m.smooth(0, .24, b) : 1 - m.smooth(.34, 1, b);
    const lid = Math.min(1, shut + (.07 + .06 * feel.worn) * (1 - feel.fear)), arc = 4 * lid * (1 - lid); /* on its way down the lid rides over the round of the eye */ set('blinkL', lid); set('blinkR', lid); set('arcL', arc); set('arcR', arc); const lids = 1 - shut; set('down', m.clamp(G[1] / .34, 0, 1) * lids); set('up', m.clamp(-G[1] / .30, 0, 1) * lids);
    // what they feel shows slowly
    const talk = say ? 1 : 0, wave = Math.sin(this.t * .83) * Math.sin(this.t * .31 + 1), M = this.mood, to = (q: string, v: number, r = 3) => { M[q] = (M[q] ?? 0) + (v - (M[q] ?? 0)) * m.damp(r, dt); set(q, M[q]); };
    to('browUp', .55 * feel.fear + talk * (.14 + .12 * wave)); to('browDown', .22 * feel.worn * (1 - feel.fear) + .06 * wave); to('squint', .24 * feel.worn * (1 - feel.fear)); to('wide', .75 * feel.fear * lids, 9); to('press', .10 * feel.worn * (1 - talk)); to('frown', .14 * feel.worn + .10 * feel.fear); to('jaw', .07 * feel.fear * (1 - talk) + .008 * Math.sin(this.t * 1.55));
    // one shape of the mouth turns into the next
    if (say) { const L = say.lips; let i = 0; while (i < L.length && L[i][0] <= say.t) i++; const a = L[i - 1], z = L[i]; if (a) { const u = z ? m.smooth(a[0], z[0], say.t) : m.smooth(0, .16, say.t - a[0]); set(a[1], a[2] * (1 - u)); if (z) set(z[1], z[2] * u); } }
    for (let i = 0; i < w.length; i++) if (Math.abs(w[i] - this.had[i]) > .002) { this.stale = true; break; } }
  /** Adds the movements up, if anything has changed. True if there is something new to send. */
  knead(): boolean {
    if (!this.stale) return false; this.stale = false; const { sum: S, w, u16, s8, i16, i8 } = this; S.fill(0); this.had.set(w);
    for (let c = 0; c < w.length; c++) { const v = w[c]; if (Math.abs(v) < .004) continue; const { at, n, p, q } = this.list[c], P = p * v, Q = q * v; for (let i = 0, o = at; i < n; i++, o += 8) { const j = u16[o >> 1] * 6; S[j] += s8[o + 2] * P; S[j + 1] += s8[o + 3] * P; S[j + 2] += s8[o + 4] * P; S[j + 3] += s8[o + 5] * Q; S[j + 4] += s8[o + 6] * Q; S[j + 5] += s8[o + 7] * Q; } }
    const f = 32767 / SPAN, g = 63.5; for (let i = 0, a = 0, b = 8, c = 0; c < S.length; i++, a += 6, b += 12, c += 6) { i16[a] = S[c] * f; i16[a + 1] = S[c + 1] * f; i16[a + 2] = S[c + 2] * f; i8[b] = m.clamp(S[c + 3] * g, -127, 127); i8[b + 1] = m.clamp(S[c + 4] * g, -127, 127); i8[b + 2] = m.clamp(S[c + 5] * g, -127, 127); } return true; }
}
