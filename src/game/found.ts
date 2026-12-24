/** The wreck. Coming round the cliffs the lamps pick up a car beside the road. It is the one you are sitting in: same colour, same plate, still warm.
 * Stop beside it and the wind stops too, and the game says its name. Drive on, and whoever sits next to you asks you to go back; nothing makes you. */
import * as m from '../engine/math'; import type { View } from './camera'; import type { Drive } from './car'; import { ease, Film, plus, slow, type Line, type Shot } from './film';
const SHOTS: Shot[] = [
  // Over your own bonnet: a car that should not be there.
  { long: 4.1, see: q => ({ eye: plus(q.car(-.95, 1.32 - .05 * q.u, -.35 + .5 * ease(q.u)), q.hand(.006)), at: q.other(0, .55, 0), mm: 50, stop: 1.2 }) },
  // Their faces, in what comes back from the wall.
  { long: 3.0, cabin: true, see: q => { const [x, , z] = q.head, side = Math.sign(x) || 1; return { eye: plus(q.car(-side * .06, .97, z + .60 - .03 * q.u), q.hand(.003)), at: q.car(side * .335, .985, z), mm: 40, stop: 1.7, on: .74, torch: q.car(side * .20, .86, z + .72), glow: .14 }; } },
  // The plate.
  { long: 5, see: q => ({ eye: plus(q.other(1.25 - .25 * ease(q.u), .86, -4.6 + .5 * ease(q.u)), q.hand(.005)), at: q.other(.10 - .10 * ease(q.u), .58, -2.05), mm: 62, stop: 1.6, /* whoever sits beside you has got out with the torch */ torch: q.other(m.lerp(.78, .05, ease(m.clamp((q.s - .5) / 1.5, 0, 1))) + .03 * Math.sin(q.s * 3.1), m.lerp(.95, .66, ease(m.clamp((q.s - .5) / 1.5, 0, 1))) + .02 * Math.sin(q.s * 4.3 + 1), -2.72) }) },
  // Both of them, and everything round them.
  { long: 11, see: q => ({ eye: plus(q.with(-17 - 5 * q.u, 10, 9 + 8 * q.u), q.hand(.03)), at: q.with(9, 1.5, 1 + .5 * q.u), mm: 32, stop: 5.6 }) },
  { long: 6, see: q => ({ eye: plus(q.with(-13 + 3 * ease(q.u), 1.5, 3.4 - .8 * ease(q.u)), q.hand(.01)), at: q.car(0, .9, 6), mm: 32, stop: 8 }) } ];
/* He said he would be home before the wind dropped. Here, for the first time, it drops. */
const SAID: Line[] = [{ at: 2.0, long: 1.9, text: 'That’s our car.', voice: 'a8' }, { at: 4.9, long: 1.9, text: 'We’re in our car.', voice: 'b4' }, { at: 8.6, long: 2.8, text: 'Two four. Seven zero.', voice: 'a9' }, { at: 13.2, long: 2.6, text: 'The wind’s dropped.', voice: 'a10' }], AHEAD: Line[] = [{ at: 0, long: 2.2, text: 'Wait. Stop the car.', voice: 'a6' }], BEHIND: Line[] = [{ at: 0, long: 2.0, text: 'Go back.', voice: 'a7' }];
const TITLE = 16.4, NIGHT = SHOTS[0].long + SHOTS[1].long + SHOTS[2].long;
export class Found extends Film {
  /** 0 at rest, 1 once the wind and the rain have stopped. */ still = 0; /** First light has to be made while the screen is black. */ dawn: () => void = () => {}; /** It is over, and you may drive. */ over: () => void = () => {}; private name = document.createElement('h1'); private lit = false; near = 1e9; private lines: Line[] | null = null; private said = 0;
  private away() { const o = this.there!, c = this.car.p; return Math.hypot(o.p[0] - c[0], o.p[2] - c[2]); }
  /** A friend's computer says when it begins; ours only follows. */ led = false; /** It has begun here: tell the friend. */ began: () => void = () => {};
  start() { if (this.t >= 0 || this.done) return; this.t = 0; this.say(null); this.bars(true, true); this.name.textContent = 'Tramontane'; this.el.append(this.name); }
  /** Every frame while you drive: is this the moment? */
  watch(dt: number, cam: View) {
    if (this.done || !this.there) return; if (this.t >= 0) { this.roll(dt, cam); return; } const d = this.away(); this.near = Math.min(this.near, d); if (!this.led && d < 21 && this.car.speed < 1.4) { this.start(); this.began(); return; }
    if (!this.lines && d < 95) { this.lines = AHEAD; this.said = 0; } else if (this.lines === AHEAD && this.near < 30 && d > this.near + 24) { this.lines = BEHIND; this.said = 0; } if (this.lines) { this.said += dt; this.speak(this.lines, this.said); } }
  /** While it is on nobody drives; the handbrake holds the car. */
  hold(yours: Drive): Drive { return this.t >= 0 && !this.done && this.t < NIGHT + 3.5 ? { throttle: 0, brake: 1, steer: 0, hand: true, analog: true } : yours; }
  private roll(dt: number, cam: View) {
    this.t += dt; const [n, t] = this.cut(SHOTS, this.t); this.speak(SAID); this.still = this.lit ? 1 : m.smooth(.5, 7.5, this.t); this.name.classList.toggle('on', this.t > TITLE && this.t < NIGHT - 1.6);
    this.black.style.opacity = String(m.smooth(NIGHT - 1.5, NIGHT - .3, this.t) * (1 - m.smooth(NIGHT + .9, NIGHT + 3.4, this.t))); if (!this.lit && this.t > NIGHT - .2) { this.lit = true; this.dawn(); }
    const k = n === SHOTS.length - 1 ? slow(m.clamp((t - 2) / (SHOTS[n].long - 2.5), 0, 1)) : 0; this.shoot(SHOTS, n, t, dt, cam, k); if (k > .5) this.bars(false, true); if (k >= 1) { this.leave(); this.over(); } }
}
