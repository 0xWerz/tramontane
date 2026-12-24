/** The first minute: two people in a car at night, in the rain. It is filmed, not played back: the car really drives, on the same road and tyres you are about to have.
 * Nothing says when it ends. The last shot comes down behind the car and stays there, and from then on the first key you touch is yours. */
import * as m from '../engine/math'; import type { View } from './camera'; import type { Car, Drive } from './car'; import { ease, Film, plus, slow, type Ground, type Line, type Shot } from './film'; import { chauffeur } from './pilot'; import type { Track } from './track';
/** The two big dials of the 240Z: how far left the revs and the speed are, how high, how far forwards. */ const DIALS = [-.329, -.511, .738, .236];
const SHOTS: Shot[] = [
  // The dials come up out of the dark, and into focus: a lens a hand's breadth from the glass, with the steering wheel behind it. From the revs, trembling at two thousand, across to the speed.
  { long: 7, cabin: true, see: q => { const k = slow(m.clamp((q.s - 1.8) / 4.8, 0, 1)), x = m.lerp(DIALS[0] + .012, m.lerp(DIALS[0], DIALS[1], .80), k); return { eye: plus(q.car(x + .034 - .050 * k, DIALS[2] + .058 - .010 * k, DIALS[3] - .225 + .012 * k), q.hand(.0007)), at: q.car(x, DIALS[2] + .003, DIALS[3]), mm: 32, stop: 5.6, on: .232 + .5 * (1 - ease(m.clamp((q.s - .9) / 2.3, 0, 1))) }; } },
  // From the other seat: wet road, wipers, as far as the lamps reach.
  { long: 5.2, cabin: true, see: q => { const [x, y, z] = q.head; return { eye: plus(q.car(-x, y - .015, z - .10), q.hand(.003)), at: q.car(-x * .30 + .25 * Math.sin(q.s * .22), y - .16, z + 6), mm: 27, stop: 1.6, on: 16 }; } },
  // The two of them, by the light of the dials.
  { long: 5.8, cabin: true, see: q => { const [x] = q.head, side = Math.sign(x) || 1; return { eye: plus(q.car(-side * (.09 - .03 * q.u), .90, .21), q.hand(.0022)), at: q.car(side * .03, .965, -.5), mm: 23, stop: 1.3, on: .80, torch: q.car(side * .06, .80, .13), glow: .085 }; } },
  // A long lens at the roadside. Two lamps between the trunks, then rain in the beams, then the car.
  { long: 6, see: q => ({ eye: plus(q.post(138, 6.05, .62), q.hand(.012)), at: q.car(.1, .62, .6), mm: 135, stop: 1.8 }) },
  // Low behind the rear wheel: the water it throws, red in the tail lamps, and the beams running on ahead.
  { long: 4.5, see: q => ({ eye: plus(q.car(-1.95 + .2 * q.u, .42, -3.7 + .5 * q.u), q.hand(.006)), at: q.car(-.35, .62, .6), mm: 30, stop: 2, on: 2.6 }) },
  // Alongside, through the pines.
  { long: 9, see: q => ({ eye: plus(q.with(5 - 7 * q.u, 18, 1.9), q.hand(.02)), at: q.car(0, .7, .4), mm: 50, stop: 1.2 }) },
  // Close. The younger one asks, and looks at the other for the answer.
  { long: 4.2, cabin: true, see: q => { const [x, , z] = q.head, side = Math.sign(x) || 1; return { eye: plus(q.car(side * (.13 - .02 * q.u), .985, z + .50), q.hand(.0016)), at: q.car(-side * .425, .955, z - .035), mm: 50, stop: 1.8, on: .745, torch: q.car(-side * .20, .78, z + .46), glow: .085 }; } },
  // Closer. The older one does not look back, and takes a while.
  { long: 5.6, cabin: true, see: q => { const [x, , z] = q.head, side = Math.sign(x) || 1; return { eye: plus(q.car(-side * (.02 - .03 * q.u), .99, z + .55), q.hand(.0016)), at: q.car(side * .405, .995, z), mm: 50, stop: 1.8, on: .69, torch: q.car(side * .36, .80, z + .46), glow: .075 }; } },
  // From high up they are one small light in a great deal of dark.
  { long: 6, see: q => ({ eye: plus(q.with(-46 + 10 * q.u, -30, 50 - 5 * q.u), q.hand(.06)), at: q.with(16, 0, 0), mm: 32, stop: 5.6 }) },
  // Down behind the car. This one ends where the driving camera is.
  { long: 9, see: q => ({ eye: plus(q.with(-22 + 9 * ease(q.u), -5.5 * (1 - ease(q.u)), 11 - 7 * ease(q.u)), q.hand(.02)), at: q.car(0, .9, 6), mm: 30, stop: 8 }) } ];
const SAID: Line[] = [
  { at: 5.6, long: 6.0, text: '…the coast road is closed, from the pass to the light. I repeat. The coast road is closed…', voice: 'radio0', radio: true },
  { at: 12.6, long: 1.9, text: 'Did you hear that?', voice: 'a1' }, { at: 14.7, long: 2.3, text: 'They close it every time it blows.', voice: 'b1' }, { at: 17.4, long: 2.1, text: 'He drove it anyway.', voice: 'a2' },
  { at: 29.4, long: 2.2, text: 'You even brake like him.', voice: 'a3' }, { at: 32.0, long: 1.8, text: 'You were four.', voice: 'b2' }, { at: 34.6, long: 2.0, text: 'I remember the sound.', voice: 'a4' },
  { at: 38.2, long: 2.8, text: 'That night. What did he say?', voice: 'a5' }, { at: 43.1, long: 3.7, text: 'That he’d be home before the wind dropped.', voice: 'b3' } ];
/** Lightning far off: when, how far round from straight ahead, how many kilometres away. The first comes in a silence, and shows their faces; the second shows for a moment how much there is out there. */
const FAR = [{ at: 17.02, turn: -.92, km: 1.65 }, { at: 49.9, turn: 1.2, km: 1.9 }];
/** Where the film starts, in samples of the road: from here it is a minute of easy bends down to the lake. */ export const START = 540;
export const LONG = SHOTS.reduce((a, q) => a + q.long, 0), LAST = LONG - SHOTS[SHOTS.length - 1].long;
export class Opening extends Film {
  /** Turns the dial, so that it can be heard. */ radio: () => void = () => {}; /** A stroke of lightning: how far round from straight ahead, and how many kilometres off. */ flash: (turn: number, km: number) => void = () => {}; private struck = 0; /** Somebody has taken the wheel. */ theirs = false; private dial = false; /** Seconds since the car was theirs and nobody took it. */ idle = 0;
  constructor(car: Car, track: Track, land: Ground, body: ArrayLike<number>, head: number[]) { super(car, track, land, body, head); this.black.style.opacity = '1'; document.body.classList.add('filming'); this.black.textContent = 'Best with headphones. Press any key.'; }
  begin() { if (this.t < 0) { this.t = 0; this.black.textContent = ''; this.bars(true); } }
  /** Straight to the last shot. */
  skip() { if (this.t >= 0 && this.t < LAST) { this.t = LAST; this.say(null); } }
  /** Who is driving. Until the last shot it is the film's driver, who keeps to sixty in the rain; after that whoever touches something first. Left alone, the car rolls to a stop. */
  drive(yours: Drive, dt: number): Drive {
    if (this.t > LAST + .8 && (yours.throttle > .05 || yours.brake > .05 || Math.abs(yours.steer) > .08 || yours.hand)) this.theirs = true; if (this.theirs) return yours;
    if (this.done) this.idle += dt; return chauffeur(this.car, this.track, Math.max(0, 17.2 - Math.max(0, this.idle - 6) * 1.2)); }
  frame(dt: number, cam: View) {
    if (this.t < 0) return; this.t += dt; const [n, t] = this.cut(SHOTS, this.t); if (this.done) return; this.speak(SAID); while (this.struck < FAR.length && this.t >= FAR[this.struck].at) { const q = FAR[this.struck++]; if (this.t < q.at + .3) this.flash(q.turn, q.km); } if (!this.dial && this.t > 4.2 && this.t < 8) { this.dial = true; this.radio(); }
    this.black.style.opacity = String(1 - m.smooth(.6, 3.6, this.t)); const k = n === SHOTS.length - 1 ? slow(m.clamp((t - 1.5) / (SHOTS[n].long - 2), 0, 1)) : 0; this.shoot(SHOTS, n, t, dt, cam, k); if (k > .55) this.bars(false, true); if (k >= 1) this.leave(); }
}
