import type { Car, Drive } from './car'; import type { Track } from './track';
/** A calm driver for demos and camera checks: looks ahead, brakes for the tightest bend it can see. */
export function pilot(c: Car, t: Track, push = .6): Drive {
  const n = t.n, v = Math.max(c.speed, 5), i = c.at, la = (i + (4 + v * .42) / t.step) % n, yaw = Math.atan2(c.R[6], c.R[8]); let e = Math.atan2(t.lerp(t.x, la) - c.p[0], t.lerp(t.z, la) - c.p[2]) - yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); let vt = 99; for (let j = 0; j < 90; j++) { const k = Math.abs(t.k[Math.floor(i + j) % n]); vt = Math.min(vt, Math.sqrt(push * 9.81 / Math.max(k, 1e-4) + 12.4 * push * Math.max(0, j * t.step - 6))); }
  return { steer: Math.max(-1, Math.min(1, -e * 5.2)), throttle: c.speed < vt - .5 ? 1 : c.speed < vt + .6 ? .35 : 0, brake: c.speed > vt + 1.5 ? Math.min(1, (c.speed - vt) * .3) : 0, hand: false, analog: true };
}
/** Somebody taking a passenger home in the rain: never faster than `most`, a light foot on the way out of a bend, early and easy on the brake. */
export function chauffeur(c: Car, t: Track, most: number): Drive {
  const d = pilot(c, t, .24), v = c.speed; d.throttle = most < 1 ? 0 : Math.min(d.throttle, Math.max(0, Math.min(.38, (most - v) * .28))); d.brake = most < 1 ? Math.max(d.brake, .15) : Math.min(d.brake, .45); return d;
}
