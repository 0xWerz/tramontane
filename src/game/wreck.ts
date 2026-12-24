/** The car you left behind. When a crash ends with the car standing broken beside the road, everything about it is kept: where it stopped, how every panel is bent, what came off and where that lies,
 * the marks the tyres drew on the way there, the wall it went through. One loop later, or the next time the game is opened, it is still standing there. Nothing here is made up: a player who never crashes never finds one.
 * Rewinding means it did not happen. Once you have driven past it and gone round again without crashing it is gone, and only the marks are left. */
import { On, type Parts } from './parts'; import type { Car } from './car'; import type { Track } from './track'; import type { Play } from './play'; import type { Solid, Solids } from './solids';
type Mark = [number[], number[], number[], number[], number, number]; type Bent = ReturnType<Parts['save']>;
export interface Saved { v: 1; n: number; paint: string; p: number[]; R: number[]; q: number[]; steer: number; wear: number[]; wheels: Record<string, number | boolean>[]; lat: string; cages: string; motor: number[]; s: (Omit<Bent['s'][0], 'fit'> & { fit: number[] | null; lie: number[] | null })[]; marks: Mark[]; ruins: [string, number][] }
const pack = (a: Float32Array | null) => { if (!a) return ''; const b = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s); };
const unpack = (s: string) => { if (!s) return null; const t = atob(s), b = new Uint8Array(t.length); for (let i = 0; i < b.length; i++) b[i] = t.charCodeAt(i); return new Float32Array(b.buffer); };
const short = (a: ArrayLike<number>, k = 1e4) => Array.from(a, x => Math.round(x * k) / k);
/** Metres: nothing appears or goes while you could see it. */ const HIDDEN = 260;
/** The car as it stands, ready to be written down. */
export function keep(car: Car, parts: Parts, paint: string, wear: number[], marks: Mark[], ruins: [string, number][]): Saved {
  const o = parts.save(); return { v: 1, n: parts.list.length, paint, p: short(car.p), R: short(car.R, 1e6), q: short(car.q, 1e6), steer: car.steer, wear: [...wear], wheels: car.wheels.map(w => ({ comp: w.comp, angle: w.angle % 6.283185, front: w.front, off: !!w.off, toe: w.toe ?? 0, bx: w.bx ?? 0, bz: w.bz ?? 0, camber: w.camber ?? 0 })), lat: pack(o.lat), cages: pack(o.cages), motor: [...o.motor],
    s: o.s.map((q, i) => ({ ...q, fit: q.fit ? [...q.fit] : null, lie: q.on === On.Gone ? [...parts.list[i].p, ...parts.list[i].q] : null })), marks: marks.map(m => [short(m[0], 1e3), short(m[1], 1e3), short(m[2], 1e3), short(m[3], 1e3), m[4], m[5]]), ruins };
}
/** Bends a second set of parts the same way. */
export function restore(parts: Parts, w: Saved) {
  parts.load0({ v: 0, lat: unpack(w.lat), cages: unpack(w.cages), motor: new Float32Array(w.motor), s: w.s.map(q => ({ ...q, fit: q.fit ? new Float32Array(q.fit) : null })) } as unknown as Bent); parts.list.forEach((q, i) => { const l = w.s[i].lie; if (l) { q.p = l.slice(0, 3); q.q = l.slice(3, 7); q.still = true; } });
}
export class Wreck {
  /** What is standing there now, if anything. */ here: Saved | null = null; /** Goes up when it changes. */ version = 0; /** Belongs to the story: your own crashes do not replace it, and it does not go away. */ fixed = false;
  private next: Saved | null = null; private made = 0; private kept = false; private was: number[] | null = null; private jolt = 0; private struck = -1; private still = 0; private clock = 0; private gone = 0; private at = 0; private met = false; private close = false; private solid: Solid | null = null; private mine: { m: Mark; t: number }[] = []; private drawn = new Set<Saved>();
  constructor(private id: string, readonly parts: Parts, private car: Car, private own: Parts, private track: Track, private play: Play, private solids: Solids, private paint: () => string, private wear: () => number[], private skid: (...m: Mark) => void) {
    try { const w = JSON.parse(localStorage.getItem(this.key) ?? 'null') as Saved | null; if (w?.v === 1 && w.n === own.list.length) { this.next = w; this.kept = true; this.gone = 1e9; } } catch { /* an old or damaged note: as if it never happened */ }
    this.at = car.at; addEventListener('pagehide', () => this.write());
  }
  private get key() { return 'tr.wreck.' + this.id; }
  private write() { if (!this.next || this.kept) return; this.kept = true; try { localStorage.setItem(this.key, JSON.stringify(this.next)); } catch { /* no room: it lasts until the page is closed */ } }
  /** Puts a wreck there that was kept before. False when it is of a car made of other parts. */
  plant(w: Saved) { if (w.v !== 1 || w.n !== this.own.list.length) return false; this.clear(); this.here = w; this.fixed = true; this.met = false; this.gone = 0; this.version++; restore(this.parts, w); this.put(w); return true; }
  /** A piece of tyre mark was laid. */
  mark(...m: Mark) { this.mine.push({ m, t: this.clock }); if (this.mine.length > 600) this.mine.splice(0, 200); }
  /** The driver took time back. */
  undo() { this.struck = -1; this.was = null; this.jolt = 0; if (this.next && !this.kept && this.clock - this.made < 14) this.next = null; }
  /** The driver is about to be put back on the road: what is left behind is what stays. */
  reset() { if (this.struck >= 0 && this.car.speed < 5) this.take(); this.struck = -1; this.was = null; this.jolt = 0; this.at = -1; this.write(); }
  private take() { const c = this.car; this.struck = -1; if (Math.abs(c.lat) < 6.5 || c.R[4] < .5) return; /* in the middle of the road it would only be in the way */ const from = this.clock; this.next = keep(c, this.own, this.paint(), this.wear(), this.mine.filter(q => from - q.t < 16 && Math.hypot(q.m[2][0] - c.p[0], q.m[2][2] - c.p[2]) < 140).map(q => q.m), this.play.ruins(c.p[0], c.p[2], 45)); this.drawn.add(this.next); this.made = this.clock; this.kept = false; this.gone = 0; }
  private away(w: Saved) { return Math.hypot(w.p[0] - this.car.p[0], w.p[2] - this.car.p[2]); }
  /** Every frame that time moves forwards. `racing`: a race has the road to itself. */
  watch(dt: number, racing: boolean) {
    const c = this.car, n = this.track.n; this.clock += dt; let step = this.at < 0 ? 0 : c.at - this.at; this.at = c.at; if (step > n / 2) step -= n; if (step < -n / 2) step += n; if (Math.abs(step) < n / 8) this.gone += step / n; const round = Math.abs(this.gone) > .6;
    if (racing) { if (this.here) { const w = this.here; this.clear(); if (!this.next) { this.next = w; this.kept = true; this.gone = 1; } } this.was = null; this.struck = -1; return; }
    // a crash is a change of speed no brake can make: more than 7 m/s inside about an eighth of a second
    if (this.was) this.jolt = this.jolt * Math.exp(-dt / .12) + Math.hypot(c.v[0] - this.was[0], c.v[2] - this.was[1]); this.was = [c.v[0], c.v[2]]; if (this.jolt > 7 && this.own.bent) { this.struck = this.clock; this.still = 0; }
    if (this.struck >= 0) { this.still = c.speed < .5 ? this.still + dt : 0; if (this.still > 1.2) this.take(); else if (this.clock - this.struck > 30) this.struck = -1; } if (this.next && !this.kept && this.clock - this.made > 14) this.write();
    if (this.next && !this.fixed && round && this.away(this.next) > HIDDEN) { this.clear(); this.here = this.next; this.next = null; this.met = false; this.gone = 0; this.version++; if (!this.drawn.has(this.here)) { this.drawn.add(this.here); for (const m of this.here.marks) this.skid(...m); } restore(this.parts, this.here); this.put(this.here); }
    const w = this.here; if (!w) return; const d = this.away(w); if (d < 45 && !this.met) { this.met = true; this.gone = 0; } if (!this.close && d < 240) { this.close = true; this.play.ruin(w.ruins); if (this.fixed && !this.drawn.has(w)) { this.drawn.add(w); for (const q of w.marks) this.skid(...q); } } else if (d > 320) this.close = false; /* its stones are swept up when you are far away, and lie there again when you come back */
    if (this.met && !this.fixed && round && d > HIDDEN && !this.next) { this.clear(); try { localStorage.removeItem(this.key); } catch { /* nothing was kept */ } }
  }
  private put(w: Saved) { const f = [w.R[6], w.R[8]], z = this.car.zcg; this.solid = { kind: 'house', x: w.p[0] - f[0] * z, z: w.p[2] - f[1] * z, r: 0, id: -1, yaw: Math.atan2(f[0], f[1]), hw: .86, hd: 2.12 }; this.solids.add(this.solid); }
  /** The story takes it off the road, or puts it back (plant). */ lift() { this.clear(); this.fixed = true; }
  private clear() { if (!this.here) return; this.play.release(this.here.ruins); if (this.solid) this.solid.gone = 1; this.solid = null; this.here = null; this.close = false; this.version++; }
}
