import * as m from '../engine/math'; import type { Car } from './car'; import { REST } from './car'; import type { Solid } from './solids';
/** A spring that settles without overshooting, solved exactly, so it moves the same at any frame rate. Unlike a plain fade its speed never jumps either, and a jump in speed is what the eye sees as a jerk. */
export class Glide { x = 0; v = 0; to(goal: number, w: number, dt: number) { const y = this.x - goal, t = (this.v + w * y) * dt, e = Math.exp(-w * dt); this.x = goal + (y + t) * e; this.v = (this.v - w * t) * e; return this.x; } set(x: number) { this.x = x; this.v = 0; return x; } }
export interface View { eye: m.Vec3; at: m.Vec3; up: m.Vec3; fov: number }
/** Where you asked to look: turned by ox, oy, this far out, and the camera settings. */
export interface Wish { view: number; ox: number; oy: number; zoom: number; dist: number; fov: number; shake: number; /** Metres higher than usual, to look over the roof at what is on the road ahead. */ lift?: number }
export interface World { height(x: number, z: number): number; near(x: number, z: number): Iterable<Solid> }
type M4 = ArrayLike<number>; const wrap = (x: number) => Math.atan2(Math.sin(x), Math.cos(x)), soft = (x: number, most: number) => most * Math.tanh(x / most), above = (a: number, b: number, k: number) => .5 * (a + b + Math.sqrt((a - b) ** 2 + k * k)); /* the higher of two, with the corner rounded off */
/**
 * The camera is a thing with mass, held behind the car by a spring. It feels what the car does: it drops back when the car pulls, comes in when it brakes, swings a little wide in corners, and carries on for a moment when the car hits something.
 * Everything it reacts to goes through a spring of its own, so bumps, gear changes and obstacles never reach the picture as a jerk.
 */
export class Camera {
  /** Where the bonnet view looks from. */ bonnet = [0, 1.16, .62];
  private cy = new Glide(); private slip = new Glide(); private calm = new Glide(); private turned = new Glide(); private far = new Glide(); private side = new Glide(); private y = new Glide(); private climb = new Glide(); private slope = new Glide(); private quick = new Glide(); private fov = new Glide(); private rush = new Glide(); private raise = new Glide(); private room = new Glide(); private px = new Glide(); private pz = new Glide(); private hx = new Glide(); private hy = new Glide(); private hz = new Glide(); private pitch = new Glide(); private roll = new Glide(); private hand = new Glide();
  private was = [0, 0, 0]; private vel = [0, 0, 0]; private jolt = 0; private back = 0; private over = new Glide(); private knock = 0; private time = 0;
  constructor(readonly out: View, private car: Car, private world: World) { this.room.x = 1; }
  /** `dt`: how far the world moved on (0 while paused). `chas`, `body`: the car's place on the ground, and its body leaning on the springs. `head`: the driver's eyes at rest. `cut`: start afresh. `rewinding`: the car is being carried, not driven. */
  frame(dt: number, chas: M4, body: M4, head: number[], ask: Wish, cut: boolean, rewinding = false) {
    const { car, was, vel } = this, sp = car.speed, dv = [0, 0, 0]; this.time += dt; 
    const flat = Math.hypot(chas[8], chas[10]) || 1, P = [car.p[0] - chas[8] / flat * car.zcg, car.p[1] - car.hcg, car.p[2] - chas[10] / flat * car.zcg]; /* the car as its centre of mass carries it: the smoothest point there is, the wheels and the nose rock about it */
    if (dt > 0) for (let k = 0; k < 3; k++) { const v = cut ? car.v[k] : (P[k] - was[k]) / dt; dv[k] = cut || rewinding ? 0 : v - vel[k]; vel[k] = v; was[k] = P[k]; }
    if (car.hit > this.knock) this.knock = Math.min(1, car.hit); this.knock *= Math.exp(-3.2 * dt); this.jolt = Math.max(0, this.jolt - dt, car.hit > .35 ? 1.5 : 0); this.rush.to(car.nitro, 7, dt);
    if (ask.view < 2) this.chase(dt, chas, P, dv, sp, ask, cut); else this.inside(dt, body, head, ask, cut);
    const s = this.knock ** 2 * (ask.view < 2 ? .045 : .025) * ask.shake, t = this.time, { eye, at } = this.out; if (s > 1e-5) for (let k = 0; k < 3; k++) { const o = (Math.sin(t * 37 + k * 8) + .7 * Math.sin(t * 23 + k * 3)) * s; eye[k] += o; at[k] += o * 1.8; } // only a real blow shakes it
  }
  private chase(dt: number, chas: M4, [px, py, pz]: number[], dv: number[], sp: number, ask: Wish, cut: boolean) {
    const { car, out: { eye, at, up }, cy } = this, low = ask.view === 1, face = Math.atan2(chas[8], chas[10]), along = car.v[0] * chas[8] + car.v[2] * chas[10], off = wrap(Math.atan2(car.v[0], car.v[2]) - face);
    // ---- which way it looks: along the nose, part of the way towards where the car is really going. After a crash it holds its nerve instead of chasing the spin
    const trust = m.smooth(3, 9, sp) * m.smooth(1.9, 1.25, Math.abs(off)), calm = cut ? this.calm.set(0) : this.calm.to(this.jolt > 0 ? 1 : 0, this.jolt > 0 ? 14 : 3, dt); this.back = along < -2 ? Math.min(1, this.back + dt * 1.4) : Math.max(0, this.back - dt * 3); const turn = this.back > .95 ? 1 : this.back < .3 ? 0 : this.turned.x > .5 ? 1 : 0, slip = off * trust * m.lerp(.30, .86, car.drift);
    if (cut) { this.slip.set(slip); this.turned.set(turn); cy.set(face + slip + turn * Math.PI); } else { const goal = face + this.slip.to(slip, 9, dt) * (1 - .85 * calm) + this.turned.to(turn, 5, dt) * Math.PI, w = m.lerp(5.6, 4.5, car.drift), most = m.lerp(2.4, .75, calm) * 2 / w; cy.to(cy.x + soft(wrap(goal - cy.x), most), w, dt); /* it can only turn so fast, and eases up to that instead of running into it */ }
    const X = Math.sin(cy.x + ask.ox), Z = Math.cos(cy.x + ask.ox), free = m.smooth(.05, .6, Math.abs(wrap(ask.ox)) + Math.abs(ask.oy)), fx = Math.sin(cy.x), fz = Math.cos(cy.x);
    // ---- where it is: its own weight against the spring that holds it
    const { far, side, y, climb } = this; if (cut) { far.set(0); side.set(0); y.set(0); climb.set(this.vel[1]); this.slope.set(chas[9]); this.quick.set(sp); } else if (dt > 0) {
      far.v -= dv[0] * fx + dv[2] * fz; far.to(0, 4.2, dt); side.v -= dv[0] * fz - dv[2] * fx; side.to(0, 6, dt);
      const c0 = climb.x; climb.to(this.vel[1], 3.6, dt); y.x -= (this.vel[1] - climb.x) * dt; y.v -= climb.x - c0; y.to(0, 4.6, dt); /* up and down it follows the hill but not the bumps */ this.slope.to(chas[9], 4.5, dt); this.quick.to(sp, 4, dt); }
    const lag = soft(far.x, far.x > 0 ? 1.7 : 1.3), wide = soft(side.x, .7), lift = py + soft(y.x, .6), q = this.quick.x, slope = this.slope.x * 4.5, ox = fx * lag + fz * wide, oz = fz * lag - fx * wide, held = 1 - .7 * free;
    const back = (low ? 4.4 : 5.35) * ask.dist - m.smooth(20, 75, q) * .55, over = low ? 0 : cut ? this.over.set(ask.lift ?? 0) : this.over.to(ask.lift ?? 0, 1.2, dt), eh = (low ? .92 : 1.50) - .6 + over, el = m.clamp(Math.atan2(eh, back) + ask.oy, -.10, 1.38), ed = Math.hypot(back, eh) * ask.zoom;
    m.set3(eye, px - X * Math.cos(el) * ed + ox * held, lift + .6 + Math.sin(el) * ed - slope * .45 * (1 - free), pz - Z * Math.cos(el) * ed + oz * held); m.set3(at, m.lerp(px + X * 5 + ox * .35, px, free), m.lerp(lift + (low ? .72 : .84) - over * .35 + slope * .5, lift + .62, free), m.lerp(pz + Z * 5 + oz * .35, pz, free)); m.set3(up, 0, 1, 0);
    this.clear(dt, px, lift + .9, pz, cut); this.ground(dt, sp, cut);
    const want = m.lerp(.93, 1.28, m.smooth(6, 80, q)) - lag * .07; this.out.fov = (cut ? this.fov.set(want) : this.fov.to(want, 3, dt)) + ask.fov * .01745 + this.rush.x * .17;
  }
  /** Never inside a house or a trunk. */
  private clear(dt: number, X: number, Y: number, Z: number, cut: boolean) {
    const { eye } = this.out, seen = new Set<Solid>([...this.world.near(X, Z), ...this.world.near(eye[0], eye[2])]), dx = eye[0] - X, dz = eye[2] - Z; let wide = 1, tight = 1, gx = 0, gz = 0;
    for (const s of seen) { if (s.gone) continue; if (s.hw) { wide = Math.min(wide, Math.max(.22, reach(s, X, Z, dx, dz, .6))); tight = Math.min(tight, Math.max(.2, reach(s, X, Z, dx, dz, .15))); } else if (s.kind === 'tree' || s.kind === 'pole') { const ax = eye[0] - s.x, az = eye[2] - s.z, d = Math.hypot(ax, az) + 1e-4, in_ = s.r + 1.1 - d; if (in_ > 0) { const a = in_ * in_ * .6 / d; gx += ax * a; gz += az * a; } } }
    const { room, px, pz } = this; if (cut) { room.set(wide); px.set(gx); pz.set(gz); } else { room.to(wide, wide < room.x ? 15 : 3.2, dt); px.to(gx, 11, dt); pz.to(gz, 11, dt); } if (room.x > tight) { room.x = tight; room.v = Math.min(0, room.v); } const r = Math.min(1, room.x);
    eye[0] = X + dx * r + px.x; eye[1] = Y + (eye[1] - Y) * (r * .6 + .4); eye[2] = Z + dz * r + pz.x; for (const s of seen) if (!s.gone && !s.hw && (s.kind === 'tree' || s.kind === 'pole')) { const ax = eye[0] - s.x, az = eye[2] - s.z, d = Math.hypot(ax, az) + 1e-4, w = s.r + .16; if (d < w) { eye[0] += ax / d * (w - d); eye[2] += az / d * (w - d); } }
  }
  /** Above the ground, and it sees a bank coming before it gets there. */
  private ground(dt: number, sp: number, cut: boolean) {
    const { eye } = this.out, v = this.vel, k = sp > 1 ? .14 : 0, h = (x: number, z: number) => Math.max(this.world.height(x, z) + .1, this.car.level(x, z)), here = h(eye[0], eye[2]), floor = Math.max(here, h(eye[0] + v[0] * k, eye[2] + v[2] * k), h(eye[0] + v[0] * k * .5, eye[2] + v[2] * k * .5)) + .34, need = above(eye[1], floor, .22) - eye[1];
    eye[1] = Math.max(eye[1] + (cut ? this.raise.set(need) : this.raise.to(need, need > this.raise.x ? 13 : 5, dt)), here + .2);
  }
  /** From the seat or the bonnet. A driver's neck takes up most of the car's pitching and rolling, so the road stays level and the cabin moves round you. */
  private inside(dt: number, b: M4, head: number[], ask: Wish, cut: boolean) {
    const { car, out: { eye, at, up }, hx, hy, hz, pitch, roll, hand } = this, seat = ask.view === 3, comp = car.wheels.reduce((q, w) => q + w.comp, 0) / 4 - REST, gx = m.clamp(car.gLat, -1.4, 1.4) * .026, gz = m.clamp(car.gLong, -1.2, 1) * -.040, gy = m.clamp(comp * -.35, -.03, .03), yaw = Math.atan2(b[8], b[10]), p = Math.asin(m.clamp(b[9], -1, 1)), r = Math.atan2(b[1], b[5]);
    if (cut) { hx.set(gx); hy.set(gy); hz.set(gz); pitch.set(p); roll.set(r); hand.set(car.cmd); } else { hx.to(gx, 8, dt); hy.to(gy, 11, dt); hz.to(gz, 8, dt); pitch.to(p, 7, dt); roll.to(roll.x + wrap(r - roll.x), 7, dt); hand.to(car.cmd, 9, dt); }
    const steady = .7 * m.smooth(.4, .85, b[5]), P = m.lerp(p, pitch.x, steady), Q = r + wrap(roll.x - r) * steady + (seat ? hx.x * 1.1 : 0), s = Math.sin(yaw), c = Math.cos(yaw), sp = Math.sin(P), cp = Math.cos(P), sr = Math.sin(Q), cr = Math.cos(Q), F = [s * cp, sp, c * cp], U = [-s * sp, cp, -c * sp], L = [c * cr + U[0] * sr, U[1] * sr, -s * cr + U[2] * sr], V = [U[0] * cr - c * sr, U[1] * cr, U[2] * cr + s * sr];
    const e = seat ? [head[0] + hx.x, head[1] + hy.x, head[2] + hz.x] : this.bonnet, { ox, oy } = ask, d = [Math.sin(ox) * Math.cos(oy) * 6 - hand.x * .7 * Math.cos(ox), -(seat ? .62 : .07) - Math.sin(oy) * 6, Math.cos(ox) * Math.cos(oy) * 6];
    for (let k = 0; k < 3; k++) { eye[k] = b[k] * e[0] + b[4 + k] * e[1] + b[8 + k] * e[2] + b[12 + k]; at[k] = eye[k] + L[k] * d[0] + V[k] * d[1] + F[k] * d[2]; up[k] = V[k]; } this.out.fov = 1 + ask.fov * .01745 + this.rush.x * .10;
  }
}
/** How much of the way from X, Z along dx, dz is clear of a house, standing off this far from its walls. */
function reach(s: Solid, X: number, Z: number, dx: number, dz: number, margin: number) {
  const c = Math.cos(s.yaw!), n = Math.sin(s.yaw!), px = X - s.x, pz = Z - s.z, o = [px * c - pz * n, px * n + pz * c], d = [dx * c - dz * n, dx * n + dz * c], h = [s.hw! + margin, s.hd! + margin]; let a = 0, b = 1;
  for (let k = 0; k < 2; k++) { if (Math.abs(d[k]) < 1e-5) { if (Math.abs(o[k]) > h[k]) return 1; continue; } const p = (-h[k] - o[k]) / d[k], q = (h[k] - o[k]) / d[k]; a = Math.max(a, Math.min(p, q)); b = Math.min(b, Math.max(p, q)); } return a < b && a > 0 ? a : 1;
}
