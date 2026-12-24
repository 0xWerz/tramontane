/** The chapters after the first night, step by step, and the pieces of film in them. The places are samples of the coast road, two metres each, counted from the pass: the hairpins, the lake at a thousand, the shelter, the tunnel, the lane to the light, the cliffs, the wreck, and up to the pass again. */
import * as m from '../engine/math'; import { fixed } from './beside'; import { LIGHT, SHELTER } from './coast'; import { ease, plus, slow, type Shot, type V } from './film'; import { chauffeur } from './pilot'; import type { Reel, Scene, Story } from './story';
const WRECK = 2336, SIGN = 14, u01 = (a: number, b: number, x: number) => m.clamp((x - a) / (b - a), 0, 1), lerp3 = (a: V, b: V, k: number): V => [m.lerp(a[0], b[0], k), m.lerp(a[1], b[1], k), m.lerp(a[2], b[2], k)];
const wreckOff = (s: Story) => { const o = s.there; return o ? s.off({ x: o.p[0], z: o.p[2] }) : 1e3; };
/** A stretch beside the road where a post can stand: no tight bend, no tunnel, no lay-by. */
const post = (s: Story, from: number) => { const t = s.w.track; for (let q = Math.ceil(from); ; q++) { const i = q % t.n; if (i > 1590 && i < 1885) { q += 1885 - i; continue; } let k = 0; for (let j = -8; j < 14; j += 3) k = Math.max(k, Math.abs(t.k[(i + j + t.n) % t.n])); if (k < 1 / 140) return q; } };
/** The two faces, by what little light there is: 1 the driver, on the right, -1 the one beside them. */
const face = (long: number, who: number, glow = .085, drift = .02): Shot => ({ long, cabin: true, see: q => { const [x, , z] = q.head, side = (Math.sign(x) || 1) * who; return { eye: plus(q.car(-side * (.03 - drift * q.u), .985, z + .54), q.hand(.0016)), at: q.car(side * (who > 0 ? .405 : .425), who > 0 ? .995 : .955, z - (who > 0 ? 0 : .035)), mm: 50, stop: 1.8, on: .70, torch: q.car(side * .30, .80, z + .46), glow }; } });
const both = (long: number, glow = .085): Shot => ({ long, cabin: true, see: q => { const [x] = q.head, side = Math.sign(x) || 1; return { eye: plus(q.car(-side * (.07 - .04 * q.u), .90, .21), q.hand(.002)), at: q.car(side * .02, .965, -.5), mm: 23, stop: 1.4, on: .80, torch: q.car(side * .06, .80, .13), glow }; } });

// ---- eleven times round: one camera that never moves, and the light that does
const LAPS = [3.2, 2.7, 2.3, 2.0, 1.75, 1.55, 1.4, 1.3, 1.2, 1.2, 3.6], HOURS = [33.1, 36.3, 40.2, 41.35, 43.6, 49.2, 54.35, 57.4, 60.6, 64.3, 65.25];
const montage: Reel = { staged: true, back: 0, shots: LAPS.map((long, i): Shot => ({ long, see: q => { const b = beside!.sign; return { eye: fixed(b, 1.35, 1.50, 5.6), at: fixed(b, -.62, 1.62, 0), mm: 35, stop: 4, on: 5.8 + 0 * i * q.s }; } })), said: [[.9, 'a24'], [6.3, 'a25'], [10.6, 'b15'], [20.0, 'a26']],
  every: (s, t) => { let i = 0, a = 0; while (i < LAPS.length - 1 && t >= a + LAPS[i]) a += LAPS[i++]; if (i !== lapNow) { lapNow = i; s.w.hours = HOURS[i]; s.w.put(34 - 2 - 9.7 * LAPS[i] * .40, 70, -2.9); if (i < LAPS.length - 1) s.w.cue(HOURS[i + 1]); } s.drive = chauffeur(s.w.car, s.w.track, 19.4); s.dim = i === LAPS.length - 1 ? m.smooth(LAPS[i] - .8, LAPS[i], t - a) : i ? m.smooth(.10, .0, t - a) : m.smooth(.80, .50, t); /* out of the dark, once its sky is there */ }, end: s => { s.drive = null; lapNow = -1; s.dim = 0; s.next(1, 0); } };
let lapNow = -1, beside: Story['w']['beside'] | null = null;

// ---- the shelter, by daylight
const count = (s: Story): Reel => { const h = s.w.beside.shelter; return { back: 3, shots: [
  { long: 3.6, see: q => ({ eye: plus(fixed(h, 5.6 - .5 * ease(q.u), 1.55, 8.2), q.hand(.012)), at: fixed(h, 0, 1.25, 0), mm: 32, stop: 4 }) },
  { long: 4.6, see: q => ({ eye: plus(fixed(h, .55 - .25 * ease(q.u), 1.46, 2.3 - 1.5 * ease(q.u)), q.hand(.008)), at: fixed(h, -.10, 1.12, -.8), mm: 32, stop: 2.8 }) },
  // along the second row, forty, fifty, and then the three that have a line to themselves
  { long: 4.0, see: q => { const k = ease(q.u); return { eye: plus(fixed(h, m.lerp(-.62, .62, k), 1.30, .12), q.hand(.004)), at: fixed(h, m.lerp(-.52, .66, k), 1.285, -.58), mm: 40, stop: 2 }; } },
  { long: 2.2, see: q => ({ eye: plus(fixed(h, -.66 - .03 * q.u, 1.13, -.06 - .05 * q.u), q.hand(.003)), at: fixed(h, -.82, 1.085, -.58), mm: 50, stop: 2 }) },
  face(2.6, 1, .0), face(1.9, -1, .0), face(3.0, 1, .0, -.02),
  // The recorder. He says it again, twenty years late.
  { long: 7.5, see: q => ({ eye: plus(q.car(-3.6, 1.25, 1.5 - .3 * q.u), q.hand(.006)), at: q.car(-.2, .98, -.12), mm: 65, stop: 1.6 }) },
  { long: 5.0, see: q => ({ eye: plus(fixed(h, -1.0, 1.05, -.25), q.hand(.004)), at: fixed(h, 2.0 - .6 * q.u, .95, 9), mm: 28, stop: 2.8, on: 9 }) },
  face(6.6, 1, .0, .01), { long: 6.5, see: q => ({ eye: plus(q.with(-15 + 3 * q.u, 2.2, 3.2), q.hand(.012)), at: q.car(0, .9, 6), mm: 32, stop: 8 }) } ],
  said: [[4.6, 'a52'], [14.5, 'b27'], [17.1, 'a53'], [18.9, 'b28'], [21.4, 'f2']] }; };

// ---- the same bolt
const bolt = (s: Story): Reel => ({ back: 3.2, shots: [
  { long: 4.2, see: q => ({ eye: plus(q.other(3.4 - .4 * ease(q.u), 1.35, 6.2), q.hand(.010)), at: q.other(.2, .60, 1.2), mm: 40, stop: 2.8 }) },
  { long: 4.0, see: q => ({ eye: plus(q.other(1.25, .78, 3.7 - .25 * q.u), q.hand(.005)), at: q.other(.60, .60, 2.0), mm: 75, stop: 1.8 }) },
  { long: 4.4, see: q => ({ eye: plus(q.car(1.30 - .1 * q.u, .74, 3.9), q.hand(.005)), at: q.car(.58, .62, 2.05), mm: 75, stop: 1.8 }) },
  { long: 9.5, see: q => ({ eye: plus(q.with(-19 - 3 * q.u, 9.5, 7 + 3 * q.u), q.hand(.02)), at: q.with(9, 1.5, 1.2), mm: 32, stop: 5.6 }) },
  { long: 6, see: q => ({ eye: plus(q.with(-13 + 3 * ease(q.u), 1.5, 3.4 - .8 * ease(q.u)), q.hand(.01)), at: q.car(0, .9, 6), mm: 32, stop: 8 }) } ],
  said: [[9.0, 'a50']], cues: [[1.2, q => q.w.shot('lever0', .30, .8)], [2.9, q => q.w.shot('lever3', .34, .7)], [5.2, q => q.w.shot('hand0', .30, .8)], [6.6, q => q.w.shot('post', .22, 1.5)], [9.6, q => q.w.shot('lever1', .32, .9)], [11.3, q => { q.blind = 0; q.w.mend(); q.w.shot('lever2', .30, 1.2); }]],
  every: (q, t) => { /* the day goes by in one look */ if (t > 12.6 && t < 22.1) { const k = slow(u01(12.8, 21.9, t)); q.w.hours = m.lerp(day0, 90.55, k); } else if (t <= 12.6) day0 = q.w.hours; }, end: q => q.next() });
let day0 = 82;

// ---- the child
const child = (s: Story): Reel => { const h = s.w.beside.shelter, c = s.w.beside.child, g = s.ghost;
  /** They stand round the car, this near, whenever the camera has looked away. */ const ring = (d: number) => (q: Story) => { q.still.ring(q.w.car, d); };
  return { back: 3, shots: [
    { long: 5.6, see: q => ({ eye: plus(fixed(h, -.95, 1.34, -.55), q.hand(.005)), at: fixed(h, 1.6 - .3 * q.u, .82, 9), mm: 28, stop: 2, on: 2.0 + 7 * ease(u01(1.6, 3.6, q.s)) }) },
    { ...both(5.0, .034) },
    { long: 4.6, see: q => ({ eye: plus(q.car(3.4, 2.3, -7.6 + .3 * q.u), q.hand(.008)), at: q.car(0, .9, 1), mm: 28, stop: 2.8 }) },
    face(3.4, -1, .036, .008),
    { long: 4.8, see: q => ({ eye: plus(q.car(3.4, 2.3, -7.6 + .3 * q.u), q.hand(.008)), at: q.car(0, .9, 1), mm: 28, stop: 2.8 }) },
    { long: 4.2, cabin: true, see: q => { const [x, y, z] = q.head; return { eye: plus(q.car(x * .55, y + .02, z + .10), q.hand(.0015)), at: q.car(1.6, y - .08, z + .20), mm: 32, stop: 1.8, on: .9 + .9 * ease(u01(.6, 2.2, q.s)) }; } },
    { long: 3.8, see: q => ({ eye: plus(fixed(h, 2.0, 1.25, 4.6 - .5 * ease(q.u)), q.hand(.006)), at: fixed(h, 0, .95, 0), mm: 35, stop: 2.8 }) },
    { ...both(5.6, .040) }, face(5.2, 1, .042, .006), face(4.6, -1, .042, -.008),
    { long: 6.6, see: q => ({ eye: plus(q.car(-1.9, 1.25, 3.6), q.hand(.006)), at: q.car(.4, .95, -9), mm: 40, stop: 2, on: 4 + 40 * ease(u01(.4, 2.6, q.s)) }) },
    // what he sees. His face stays in the dark
    { long: 4.4, see: q => ({ eye: plus(g.at(-.05 + .02 * q.u, 1.09, -1.02 + .03 * q.u), q.hand(.0016)), at: g.at(-1.9, .92, 8), mm: 28, stop: 2, on: 9 }) },
    // and who sits beside him now, looking at the shelter
    { long: 4.2, see: q => ({ eye: plus(g.at(-.27 + .02 * q.u, 1.00, -.94), q.hand(.0014)), at: g.at(.50, .915, -.26), mm: 35, stop: 2, on: .82, torch: g.at(.22, .80, .10), glow: .05 }) },
    face(4.0, 1, .05, .004),
    // the sky grows light behind the two cars
    { long: 9.4, see: q => ({ eye: plus(q.with(17 + 5 * ease(q.u), 3.4, 1.3 + 3.4 * ease(q.u)), q.hand(.012)), at: q.with(-24, -.5, 3.2 + 3.2 * ease(q.u)), mm: 32, stop: 4, on: 24 }) },
    { long: 6, see: q => ({ eye: plus(q.with(-13 + 3 * ease(q.u), 1.5, 3.4 - .8 * ease(q.u)), q.hand(.01)), at: q.car(0, .9, 6), mm: 32, stop: 8 }) } ],
    said: [[1.4, 'a72'], [7.0, 'a73'], [32.5, 'c1'], [34.6, 'b39'], [37.2, 'c2'], [39.4, 'b40'], [42.6, 'c3'], [53.4, 'f4'], [58.2, 'b41'], [62.4, 'f5'], [66.4, 'a74']],
    cues: ([[.01, ring(16)], [10.4, ring(8.5)], [15.1, ring(4.5)], [18.5, ring(1.5)], [23.0, ring(.75)], [27.4, q => { /* the shelter is empty: somebody has got in */ const w = q.w.car, R = w.R; c.yaw = Math.atan2(R[6], R[8]); for (let k = 0; k < 3; k++) (c as unknown as Record<string, number>)['xyz'[k]] = w.p[k] - R[3 + k] * (w.hcg + .30) - R[6 + k] * 1.02 + R[k] * .05; c.sit = true; q.w.beside.things.version++; }], [27.5, q => q.w.shot('hand1', .28, .9, -.4)],
      [52.4, q => { q.see = [0, 1, -10]; }], [66, q => { q.see = null; }], [42.4, q => { q.ghost.show(q.pos - 70, 17); q.ghost.gap = [-10.5, -10.5]; q.ghost.draws = true; }], [55.5, q => { q.ghost.stop = true; }], [50.6, q => { q.still.clear(); c.hidden = true; q.w.beside.things.version++; }], [53.2, q => { q.ghost.boy = c; }], [59.0, q => { q.ghost.lit = 1; }], [62.0, q => { q.base = 0; }]] as [number, (q: Story) => void][]).sort((a, b) => a[0] - b[0]),
    every: (q, t) => { if (t > 56 && t < 80) q.w.hours = m.lerp(night0, 102.33, slow(u01(56, 73, t))); else if (t <= 56) night0 = q.w.hours; q.front = { lead: 60, tail: 16 }; }, end: q => { q.w.engine(true); q.engine = true; q.lamps = true; q.next(); } }; };
let night0 = 99.7;

// ---- the light
const light = (s: Story): Reel => { const L = s.w.beside.light, c = s.w.track, cliff = (i: number, right: number, up: number): V => [c.x[i] - c.tz[i] * right, c.y[i] + up, c.z[i] + c.tx[i] * right]; const T = 73;
  return { back: 4, shots: [
    { long: 6.5, see: q => ({ eye: plus(fixed(L, 11 - q.u, 1.6, 25), q.hand(.01)), at: fixed(L, 1.5, 7.5, 0), mm: 28, stop: 4 }) },
    face(3.6, 1, .0, .006),
    { long: 17, see: q => { const k = slow(u01(2.0, 16, q.s)); return { eye: plus(fixed(L, -6.5 - 2 * k, 1.5 + .6 * k, 21 + 3 * k), q.hand(.008)), at: lerp3(fixed(L, 1.2, 2.6, 0), fixed(L, .2, 20.5, 0), k), mm: 35, stop: 4 }; } },
    { long: 8, see: q => ({ eye: plus(fixed(L, -9 + 1.5 * q.u, 24.5, 15), q.hand(.02)), at: fixed(L, 0, 22.2, 0), mm: 60, stop: 2.8 }) },
    { long: 14, see: q => ({ eye: plus(cliff(1908, 1.2 + q.u, 1.7), q.hand(.01)), at: [L.x, L.y + 17, L.z], mm: 60, stop: 8 }) },
    { long: 13, see: q => ({ eye: plus([L.x + 260 - 25 * q.u, L.y + 46 + 6 * q.u, L.z + 150], q.hand(.08)), at: [L.x - 10, L.y + 58, L.z], mm: 32, stop: 8 }) },
    { long: 13, see: q => ({ eye: plus(cliff(1150, -9, 3.4 + 1.2 * q.u), q.hand(.01)), at: cliff(1240, 0, 3), mm: 32, stop: 8 }) },
    { long: 8, see: q => ({ eye: plus(q.car(2.6 - .5 * ease(q.u), 1.5, -6.6), q.hand(.01)), at: q.car(0, 1.6, 6), mm: 32, stop: 8 }) } ],
    said: [[39.4, 'r2']], cues: [[.5, q => q.switch(false)], [1.6, q => q.w.shot('hand0', .26, .9)],
      // a lamp in the house, then up the stairs, one window after another
      ...[[11.6, 1], [13.0, 4], [15.2, 5], [17.0, 6], [18.8, 7], [20.6, 8], [22.4, 9], [24.2, 10]].map(([t, a], i): [number, (q: Story) => void] => [t, q => { q.w.beside.light.a = a; q.w.beside.things.version++; q.w.shot('lever' + i % 3, .035, 1.4 - .07 * i, .2); }]), [27.6, q => { q.w.shot('lever3', .10, .6); q.w.tune('dawn'); }], [51.0, q => q.w.names(1)], [61.0, q => q.w.names(0)], [64.6, q => q.w.names(2)], [T, q => q.w.names(0)]],
    every: (q, t) => { const l = q.w.beside.light; l.b = Math.max(l.b ?? 0, ease(u01(28, 33.5, t))); q.front = { lead: 60, tail: 30 }; if (t < 40) { q.w.hours = Math.min(q.w.hours, 102.40); dawn0 = q.w.hours; } else q.w.hours = t < 62 ? m.lerp(dawn0, 102.66, u01(40, 62, t)) : m.lerp(102.66, 103.9, slow(u01(62, 80, t))); }, end: q => q.next() }; };
let dawn0 = 102.4;

export const SCENES: Scene[] = [
  { id: 'tape', name: 'Nine', at: WRECK, hours: 30.27, miles: 9, enter: s => { beside = s.w.beside; s.night = false; s.base = 1; s.w.wreck(true); s.w.beside.open = 0; s.w.beside.child.hidden = true; s.ghost.hide(); s.blind = 0; }, steps: [
    { when: s => s.since > 2.2, run: s => s.talk('a11', 'b5', 'a12', .6, 't1', .8, 'a13', 'b6', 'a14') },
    { when: s => s.w.car.speed > 6, set: s => { s.base = 0; } },
    { when: s => s.to(3172) && s.quiet(), run: s => s.talk('b7', 'a15', 'b8') },
    { when: s => s.to(820) && s.quiet(), run: s => s.talk('a16', 'b9', 'a17', .5, 'b10') },
    { when: s => s.to(1868), run: s => s.talk('a18', 'b11', .5, 'a19', 'b12') },
    { when: s => s.to(2290), run: s => s.talk('a20', 'b13', .4, 'a21') },
    { when: s => s.to(SIGN - 6, 1), run: s => s.talk('a22', 'b14', 'a23') },
    { when: s => s.to(56, 1) && s.quiet(.6), run: s => s.play(montage) } ] },
  { id: 'grass', name: 'The grass', at: 452, hours: 65.7, miles: 9, cut: 66, enter: s => { beside = s.w.beside; s.night = true; s.base = 0; s.w.wreck(false); s.w.beside.open = 0; s.ghost.hide(); s.blind = 0; s.still.line(1204, 1610, 24, 7177, { grow: .9, field: .34 }); s.still.line(1732, 1846, 9, 5113, { grow: .1 }); s.still.line(1990, 3130, 32, 911, { field: .2, grow: .2 }); s.w.beside.put(s.w.beside.child, { at: SHELTER.at, lat: -SHELTER.left - .7 }); s.w.beside.child.sit = false; }, steps: [
    { when: s => s.since > 2.6, run: s => s.talk('r1', .7, 'a27', 'b16') },
    { when: s => s.to(1104), set: s => { s.base = 1; } },
    { when: s => s.to(1166), run: s => s.talk('a28', 'b17', 'a29') },
    { when: s => s.to(1206), run: s => s.talk('a30', 'b18', 'a31', 'b19') },
    { when: s => s.to(1608), run: s => s.cry('a32', 'b20', 'a33', 'b21') },
    { when: s => s.to(1836), set: s => { s.ghost.show(s.pos + 74, 19); s.ghost.gap = [52, 125]; s.ghost.pace = 20; }, run: s => s.talk(1.0, 'a37', 'b22', 'a38') },
    { when: s => s.to(2100), set: s => { s.w.beside.miles = 7; } },
    { when: s => s.to(SIGN - 4), run: s => s.talk('a39', 'b23', 'a40') },
    { when: s => s.to(66) && s.quiet(), run: s => s.next() } ] },
  { id: 'ahead', name: 'The one ahead', at: 66, hours: 67.2, miles: 7, enter: s => { s.night = true; s.base = 1; s.w.wreck(false); s.w.beside.open = 0; s.w.beside.child.hidden = true; s.blind = 0; if (!s.ghost.on) s.ghost.show(s.pos + 62, 17); s.ghost.gap = [9, 120]; s.ghost.pace = 16.5; s.still.line(170, 1580, 38, 3301, { field: .25, grow: .15 }); s.still.line(1890, 3150, 30, 8219, { field: .25, grow: .1 }); }, steps: [
    { when: s => s.since > 4.5, run: s => s.talk('a41') },
    { when: s => s.ghost.ahead < 15.5 && s.quiet(), run: s => s.talk('a9', .5, 'b24', 'a42') },
    { when: s => s.quiet(1.6), set: s => { s.ghost.gap = [92, 150]; s.ghost.pace = 21; } },
    { when: s => s.ghost.ahead > 84, arg: s => post(s, s.ghost.s + 6), set: (s, x) => { s.spot = x; } },
    { when: s => s.ghost.s > s.spot + 1, set: s => s.tie(s.spot), run: s => s.talk('a43') },
    { when: s => s.got || s.missed, arg: s => s.got ? 0 : post(s, s.pos + 170), set: (s, x) => { if (x) { s.tie(x); s.st--; } else { s.untie(); s.base = 0; s.ghost.gap = [200, 900]; s.ghost.pace = 25; } }, run: (s, x) => { if (x) s.cry('a44'); else { s.w.shot('lever3', .3, 1.1, -.5); s.cry('a45', .9, 'f1', 1.0, 'a46', 'b25', .5, 'a47'); } } },
    { when: s => s.ghost.ahead > 300 || s.since > 30, set: s => s.ghost.hide() },
    { when: s => s.quiet(1.5), set: s => { s.blind = .01; } },
    { when: s => s.since > 9, run: s => s.next() } ] },
  { id: 'five', name: 'The one ahead', at: 3118, hours: 70.6, miles: 5, cut: 64, enter: s => { s.night = false; s.base = 0; s.w.wreck(false); s.ghost.hide(); s.blind = 1; s.w.beside.child.hidden = true; }, steps: [
    { when: s => s.to(SIGN - 6), run: s => s.talk('a48') },
    { when: s => s.to(48), run: s => s.next() } ] },
  { id: 'count', name: 'Sixty-three', at: 1268, hours: 83.0, miles: 5, cut: 62, enter: s => { s.night = false; s.base = 0; s.w.wreck(true); s.w.beside.open = 0; s.ghost.hide(); s.blind = 1; s.w.beside.child.hidden = true; }, steps: [
    { when: s => s.since > 3.4, run: s => s.talk('a49', .4, 'b26') },
    { when: s => s.to(1556), run: s => s.talk('a51') },
    { when: s => s.off(s.w.beside.shelter) < 21 && s.w.car.speed < 1.2, run: s => s.play(count(s)), miss: { when: s => s.off(s.w.beside.shelter) > 60 && s.off(s.w.beside.shelter) < 130 && s.pos > s.mark(SHELTER.at), id: 'a7' } },
    { when: s => !s.filming && s.w.car.speed > 5 && s.since > 5, run: s => s.talk(.6, 'a54', .5, 'b29', .7, 'b30', 'b31', .5, 'a55', .6, 'b32', 'a56', .8, 'b33', .9, 'b34') },
    { when: s => s.to(2262) && s.quiet(.4), run: s => s.talk('a6') },
    { when: s => wreckOff(s) < 21 && s.w.car.speed < 1.3 || s.to(3140), arg: s => +(wreckOff(s) < 21), run: (s, x) => { if (x) s.play(bolt(s)); else s.fade(.9, 1.2, () => { s.w.put(2384, 60); s.enter(5); s.w.hours = 90.6; s.blind = 1; }); }, miss: { when: s => wreckOff(s) > 45 && wreckOff(s) < 110 && s.to(WRECK), id: 'a7' } } ] },
  { id: 'gap', name: 'The gap', at: WRECK, hours: 90.6, miles: 3, enter: s => { s.night = true; s.base = 0; s.w.wreck(true); s.w.beside.open = 0; s.ghost.hide(); s.still.line(2560, 3150, 20, 6007, { grow: .5, field: .25 }); s.still.row(430, 41); s.still.row(772, 87); s.still.row(1092, 133); s.still.line(110, 1650, 36, 4421, { grow: .5, field: .3 }); s.still.line(2700, 3150, 10, 2221, { grow: .2 }); s.w.beside.put(s.w.beside.child, { at: SHELTER.at, lat: -SHELTER.left - .7 }); s.w.beside.child.sit = false; }, steps: [
    { when: s => s.to(2372) && s.w.car.speed > 6, run: s => s.talk('a57', 'b35', .5, 'a58') },
    { when: s => s.to(2496), set: s => { s.base = 1; } },
    { when: s => s.to(2530), arg: s => post(s, s.pos + 62), set: (s, x) => s.tie(x) },
    { when: s => s.got || s.missed || s.to(3176), arg: s => s.got || s.to(3176) ? 0 : post(s, s.pos + 150), set: (s, x) => { if (x) { s.tie(x); s.st--; } else s.untie(); }, run: (s, x) => { if (x) s.cry('a44'); else if (s.got) { s.w.shot('lever3', .3, 1.1, -.5); s.talk(1.2, 'f3'); } } },
    { when: s => s.to(SIGN - 6) && s.quiet(), run: s => s.talk('a66') },
    { when: s => s.to(374), run: s => { s.cry('a59', 'a60'); s.w.note(s.w.pad() ? 'Press left on the D-pad to put the lamps out' : 'Press L to put the lamps out', 5200); } },
    { when: s => !s.lamps || s.to(470), run: s => { if (!s.lamps) s.talk('a61', 'b36'); } },
    { when: s => s.to(1734), set: s => { s.base = 0; } },
    { when: s => s.to(1776) && s.quiet(), run: s => s.talk('a62', .6, 't1', .4, 'a63', 'b37', 'a64', 1.0, 't2', .8, 'a65') },
    { when: s => s.to(WRECK), set: s => { s.w.beside.miles = 1; }, run: s => s.w.shot('post', .24, 1.4, -.6) },
    { when: s => s.to(2700, 0) && s.pos > s.mark(WRECK, 1) + 300, set: s => { s.base = 1; } },
    { when: s => s.to(SIGN - 6, 1), run: s => s.talk('a67') },
    { when: s => s.to(46, 1), run: s => s.next() } ] },
  { id: 'round', name: 'Count me round', at: 46, hours: 99.7, miles: 1, enter: s => { s.night = true; s.base = 1; s.w.wreck(false); s.w.beside.open = 0; s.ghost.hide(); s.w.hours = 99.7; s.pace = .15; s.front = { lead: 60, tail: -9 }; s.still.line(140, 1625, 46, 977, { grow: .35, field: .12 }); [[262, 1.5], [345, -3.6], [420, 3.4], [424, -.4], [520, -2.4], [640, 2.9], [715, -4.1], [718, .3], [820, 4.2], [905, -1.6], [990, 2.2], [994, -4.6], [1085, -.8], [1180, 3.6], [1184, 1.0], [1290, -3.2], [1378, 2.4], [1460, -1.2], [1464, 4.4], [1545, -4.2], [1549, 1.8]].forEach(([at, lat], i) => s.still.stand(at, lat, i)); s.w.beside.put(s.w.beside.child, { at: SHELTER.at, lat: -SHELTER.left - .7 }); s.w.beside.child.sit = false; }, steps: [
    { when: s => s.since > 3.2, run: s => { s.talk('a68', .4, 'b38', 1.0, 'a69'); } },
    { when: s => s.quiet(.2), run: s => { if (s.lamps) s.w.note(s.w.pad() ? 'Press left on the D-pad to put the lamps out' : 'Press L to put the lamps out', 6000); } },
    { when: s => s.to(1592), run: s => s.talk('a70') },
    { when: s => s.off(s.w.beside.shelter) < 23 && s.w.car.speed < 1.3, run: s => { s.talk('a71'); if (s.engine) s.w.note(s.two && !s.w.duo.drives ? 'The driver can turn the engine off' : s.w.pad() ? 'Press down on the D-pad to turn the engine off' : 'Press I to turn the engine off', 7000); }, miss: { when: s => s.to(1690) && s.off(s.w.beside.shelter) < 170, id: 'a7' } },
    { when: s => !s.engine && s.w.car.speed < .5 && s.quiet(.4), run: s => s.play(child(s)) } ] },
  { id: 'light', name: 'The light', at: SHELTER.at, hours: 102.33, miles: 1, enter: s => { s.night = false; s.base = 0; s.calm = 0; s.w.wreck(false); s.w.beside.open = 1; s.w.beside.child.hidden = true; s.pace = .05; s.front = { lead: 60, tail: 18 }; s.ghost.show(s.pos - 10, 0); s.ghost.boy = s.w.beside.child; s.ghost.gap = [-23, -23]; s.ghost.pace = 20; s.blind = 0; }, steps: [
    { when: s => s.since > 1.6, run: s => s.talk('b42', .6, 'f6') },
    { when: s => s.to(1772), run: s => s.talk('a75', .4, 'b43') },
    { when: s => s.to(1884), run: s => s.talk('a76', .5, 'b44') },
    { when: s => s.lane() > 14, set: s => { s.ghost.stop = true; }, miss: { when: s => s.to(2016) && s.lane() < 0, id: 'a7' } },
    { when: s => s.lane() > 120, set: s => s.ghost.hide(), run: s => s.talk(1.6, 'a77', .8, 'b45') },
    { when: s => s.off({ x: -LIGHT.e, z: LIGHT.n }) < 36 && s.w.car.speed < 1.3 && s.quiet(), run: s => s.play(light(s)) } ] },
  { id: 'after', name: 'The coast road is open', at: 1900, hours: 103.9, miles: 1, enter: s => { s.night = false; s.base = 0; s.calm = 0; s.w.wreck(false); s.w.beside.open = 1; s.w.beside.child.hidden = true; s.ghost.hide(); s.blind = 0; const l = s.w.beside.light; l.a = 10; l.b = 1; s.w.beside.things.version++; }, steps: [] } ];
/** From here on the road is simply open. */ export const LAST = SCENES.length - 1;
