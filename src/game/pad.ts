import type { Car, Drive } from './car'; import { opt } from './settings'; import { clamp, smooth } from '../engine/math';
/** Buttons by their place on the controller, in the order browsers report them. */
const B = { a: 0, b: 1, x: 2, y: 3, lb: 4, rb: 5, lt: 6, rt: 7, view: 8, menu: 9, l3: 10, r3: 11, up: 12, down: 13, left: 14, right: 15 };
export type Button = keyof typeof B;
/** What each button does, as shown on the title screen and in Settings. */
export const LAYOUT: [string, string][] = [['Right trigger', 'Gas'], ['Left trigger', 'Brake and reverse'], ['Left stick', 'Steer'], ['Right stick', 'Look around'], ['A', 'Handbrake'], ['RB or LB', 'Nitro'], ['Hold Y', 'Rewind'], ['B and X', 'Gear up and down'], ['View', 'Change camera'], ['Press right stick', 'First person'], ['Press left stick', 'Change places with your friend'], ['D-pad up', 'Back to the road, repaired'], ['D-pad left', 'Choose a track'], ['Menu', 'Settings']];
const free = (v: number, dead: number) => Math.abs(v) < dead ? 0 : Math.sign(v) * Math.min(1, (Math.abs(v) - dead) / (.98 - dead));
/**
 * An Xbox controller, or any other with the same layout. Whichever was touched last, keys or controller, is in charge, so a resting thumb never hands the car back to the keyboard half way round a bend.
 * The stick and triggers go to the car exactly as they are held: nothing steers or brakes for you.
 */
export class Pad {
  /** The controller was the last thing touched. */ on = false; /** Y is held. */ rewind = false; /** Where the right stick points: right and up are positive. */ look = [0, 0];
  onPress: (b: Button) => void = () => {}; onFound: () => void = () => {}; onLost: () => void = () => {};
  private was: boolean[] = []; private since = new Map<number, number>(); private now: Drive = { throttle: 0, brake: 0, steer: 0, hand: false, boost: false, analog: true }; private id = ''; private wait = 0; private buzz = false; private shift = 0; private gear = 1;
  private find() { let best: Gamepad | null = null; for (const p of navigator.getGamepads?.() ?? []) if (p?.connected && p.axes.length > 1 && p.buttons.length > 7 && (!best || p.timestamp > best.timestamp)) best = p; return best; }
  /** Once a frame. `menu` is true while the settings are open: there, holding a direction repeats it. */
  poll(menu: boolean) {
    const p = this.find(); if (!p) { if (this.id) { this.id = ''; this.on = this.rewind = false; this.was = []; this.look = [0, 0]; Object.assign(this.now, { throttle: 0, brake: 0, steer: 0, hand: false, boost: false }); this.onLost(); } return; }
    if (p.id !== this.id) { this.id = p.id; this.onFound(); }
    // Some browsers hand over raw numbers for controllers they do not know: there the triggers are axes that rest at -1
    const raw = p.mapping !== 'standard' && p.axes.length >= 6, trig = (b: number, a: number) => Math.max(0, free(raw ? this.woke(a, p.axes[a]) : p.buttons[b]?.value ?? 0, .03)), x = free(p.axes[0], .08), rx = free(p.axes[raw ? 3 : 2] ?? 0, .14), ry = free(p.axes[raw ? 4 : 3] ?? 0, .14), gas = trig(B.rt, 5), stop = trig(B.lt, 2), t = performance.now(), down = p.buttons.map(b => b.pressed);
    if (menu) { down[B.up] ||= p.axes[1] < -.6; down[B.down] ||= p.axes[1] > .6; down[B.left] ||= p.axes[0] < -.6; down[B.right] ||= p.axes[0] > .6; }
    if (Math.abs(x) > .25 || Math.abs(rx) > .3 || Math.abs(ry) > .3 || gas > .12 || stop > .12 || down.some(Boolean)) this.on = true; // a clear push, so a worn stick that never quite rests cannot take the car from the keyboard
    Object.assign(this.now, { throttle: gas, brake: stop, steer: Math.sign(x) * Math.abs(x) ** opt.stick, hand: !!down[B.a], boost: !!(down[B.rb] || down[B.lb]) }); this.rewind = !!down[B.y]; this.look = [rx, -ry];
    for (const k of Object.keys(B) as Button[]) { const i = B[k], d = !!down[i]; if (d && !this.was[i]) { this.since.set(i, t + 380); this.onPress(k); } else if (d && menu && i >= B.up && t > this.since.get(i)!) { this.since.set(i, t + 85); this.onPress(k); } this.was[i] = d; }
  }
  private rest = new Set<number>(); /** A raw trigger reads 0 until it is first touched, which would look like half gas. */ private woke(a: number, v: number) { if (v !== 0) this.rest.add(a); return this.rest.has(a) ? (v + 1) / 2 : 0; }
  drive(): Drive { return this.now; }
  /** What the hands would feel: tarmac, grass, tyres letting go, a gear going in, a hit. Where the controller can, the triggers shake too: the left when a wheel locks, the right when one spins. */
  feel(dt: number, car: Car, d: Drive) {
    if (car.gear !== this.gear) { this.gear = car.gear; this.shift = .09; } this.shift = Math.max(0, this.shift - dt); if ((this.wait -= dt) > 0) return; this.wait = .05; const p = this.on && opt.rumble > 0 ? this.find() : null, m = (p as any)?.vibrationActuator; if (!m?.playEffect) return;
    let slide = 0, grass = 0, lock = 0, spin = 0; for (const w of car.wheels) { slide = Math.max(slide, w.slide * (1 - w.grass)); grass += w.grass / 4; const k = w.t.k; if (w.load > 200 && car.speed > 3) lock = Math.max(lock, smooth(.12, .5, -k) * d.brake); if (w.load > 200 && !w.front) spin = Math.max(spin, smooth(.12, .7, k) * d.throttle); }
    const go = smooth(2, 22, car.speed), near = smooth(.6, 1, car.limit) * smooth(6, 14, car.speed), K = opt.rumble, low = clamp((car.hit * .95 + grass * go * .34 + slide * .22 + (this.shift > 0 ? .30 : 0)) * K, 0, 1), high = clamp((go * .05 + near * .16 + slide * .34 + grass * go * .24 + car.hit * .5) * K, 0, 1), l = clamp(lock * .7 * K, 0, 1), r = clamp(spin * .55 * K, 0, 1);
    if (low + high + l + r < .03) { if (this.buzz) { this.buzz = false; void m.reset?.()?.catch?.(() => {}); } return; } this.buzz = true; const four = m.effects?.includes?.('trigger-rumble'); void m.playEffect(four ? 'trigger-rumble' : 'dual-rumble', { duration: 90, strongMagnitude: low, weakMagnitude: high, ...(four ? { leftTrigger: l, rightTrigger: r } : {}) })?.catch?.(() => {});
  }
  quiet() { if (!this.buzz) return; this.buzz = false; void (this.find() as any)?.vibrationActuator?.reset?.()?.catch?.(() => {}); }
}
