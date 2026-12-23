/**
 * Wheel geometry of the Datsun S30 (240Z), solved from measured points rather than guessed. Front: MacPherson strut. Points (inches, from the car's centre line and base datum) were
 * measured by HybridZ members: strut top 17.9 out and 23.1 up, lower arm pivot 11.625 out and 1.56 up, arm 11.2 long, rack joints 24.25 apart at 3.12 up. Rear: Chapman strut on a wide lower arm.
 * The linkage is solved once over the whole travel, and the car reads camber, steer and sideways movement from the result.
 */
const IN = .0254; export interface Curve { camber: number; toe: number; out: number; slope: number }
export interface Geometry { /** At a wheel travel in metres, up positive: radians of camber (negative leans in at the top), radians of toe (positive points out), metres the tyre moves outwards, and how fast that changes. */ at(z: number, o: Curve): Curve; readonly mr: number; /** One rigid axle carries both wheels, so they lean together. */ readonly beam?: boolean }
const STEP = .004, N = 61, MID = 30;
interface Points { top: [number, number]; arm: [number, number]; len: number; /** Height of the ball joint above the ground at rest, strut lean of the spindle, scrub: ball joint to tyre centre. */ ball: number; rim: number; tie?: { inner: [number, number]; up: number; ahead: number } }
/** Solves a strut and lower arm in the plane across the car, then follows the track rod for bump steer. */
export function strut(p: Points, camber0: number, toe0: number, mr: number): Geometry {
  const S = p.top, A = p.arm, joint = (bz: number): [number, number] => { const dz = bz - A[1]; return [A[0] + Math.sqrt(Math.max(p.len * p.len - dz * dz, 1e-6)), bz]; }, lean = (b: [number, number]) => Math.atan2(b[0] - S[0], S[1] - b[1]), b0 = joint(p.ball), l0 = lean(b0), raw: number[][] = [];
  for (let i = 0; i < N; i++) { // the tyre's lowest point is carried by the upright, which turns with the strut
    const t = (i - MID) * STEP, b = joint(p.ball + t), tilt = lean(b) - l0, c = Math.cos(tilt), s = Math.sin(tilt), rx = p.rim, rz = -p.ball, out = b[0] + rx * c - rz * s - (b0[0] + rx), up = b[1] + rx * s + rz * c - (b0[1] + rz); let toe = 0;
    if (p.tie) { const T = p.tie, ox = b[0] - T.up * Math.sin(lean(b)), oz = b[1] + T.up * Math.cos(lean(b)), ox0 = b0[0] - T.up * Math.sin(l0), oz0 = b0[1] + T.up * Math.cos(l0), rod = Math.hypot(ox0 - T.inner[0], oz0 - T.inner[1]), reach = Math.sqrt(Math.max(rod * rod - (oz - T.inner[1]) ** 2, 1e-6)) + T.inner[0]; toe = (ox - reach) / T.ahead; }
    raw.push([up, -tilt, toe, out]); }
  return table(raw, camber0, toe0, mr);
}
/** Reads a solved linkage at even steps of wheel travel. `span`: furthest travel it has to cover, m. */
function table(raw: number[][], camber0: number, toe0: number, mr: number, span = 0): Geometry {
  const read = (z: number, k: number) => { let i = 0; while (i < N - 2 && raw[i + 1][0] < z) i++; const a = raw[i], b = raw[i + 1], t = (z - a[0]) / (b[0] - a[0]); return a[k] + (b[k] - a[k]) * t; }, H = span ? span / 20 : .06 / 15, tab = Array.from({ length: 41 }, (_, i) => { const z = (i - 20) * H; return [read(z, 1) + camber0, read(z, 2) + toe0, read(z, 3), (read(z + .003, 3) - read(z - .003, 3)) / .006]; });
  return { mr, at(z, o) { const u = Math.max(0, Math.min(39.999, z / H + 20)), i = Math.floor(u), t = u - i, a = tab[i], b = tab[i + 1]; o.camber = a[0] + (b[0] - a[0]) * t; o.toe = a[1] + (b[1] - a[1]) * t; o.out = a[2] + (b[2] - a[2]) * t; o.slope = a[3] + (b[3] - a[3]) * t; return o; } };
}
/** Two unequal wishbones and an upright, solved in the plane across the car. Points in metres: out from the centre line, up from the ground. */
export function wishbones(p: { upper: [number, number]; lu: number; lower: [number, number]; ll: number; /** Lower ball joint's height at rest, distance between the ball joints, and from the lower one out to the middle of the tread. */ ball: number; tall: number; rim: number }, camber0: number, toe0: number, mr: number, span: number, steer = 0): Geometry {
  const low = (y: number) => { const d = y - p.lower[1]; return [p.lower[0] + Math.sqrt(Math.max(p.ll * p.ll - d * d, 1e-6)), y]; }, high = (b: number[]) => { const dx = b[0] - p.upper[0], dy = b[1] - p.upper[1], d = Math.hypot(dx, dy), a = (p.lu * p.lu - p.tall * p.tall + d * d) / (2 * d), h = Math.sqrt(Math.max(p.lu * p.lu - a * a, 0)), ux = dx / d, uy = dy / d, q = [[p.upper[0] + ux * a - uy * h, p.upper[1] + uy * a + ux * h], [p.upper[0] + ux * a + uy * h, p.upper[1] + uy * a - ux * h]]; return q[0][1] > q[1][1] ? q[0] : q[1]; }, lean = (b: number[], t: number[]) => Math.atan2(b[0] - t[0], t[1] - b[1]);
  const b0 = low(p.ball), l0 = lean(b0, high(b0)), raw = Array.from({ length: N }, (_, i) => { const t = (i - MID) * span * 1.25 / MID, b = low(p.ball + t), tilt = lean(b, high(b)) - l0, c = Math.cos(tilt), s = Math.sin(tilt), out = b[0] + p.rim * c + p.ball * s - (b0[0] + p.rim), up = b[1] + p.rim * s - p.ball * c - (b0[1] - p.ball); return [up, -tilt, steer * up, out]; });
  return table(raw, camber0, toe0, mr, span);
}
/** A semi-trailing arm: it swings on a slanting hinge, so the wheel leans in and toes in steadily as it rises. Rates in radians per metre. */
export const trailing = (camber0: number, toe0: number, gain: number, toeGain: number, slope: number, mr: number): Geometry => ({ mr, at(z, o) { o.camber = camber0 + gain * z; o.toe = toe0 + toeGain * z; o.out = slope * z; o.slope = slope; return o; } });
/** A solid axle on leaf springs. The wheels stay square to the axle; `roll`: height of the axle's roll centre over half the track. */
export const beam = (roll: number, mr: number): Geometry => ({ mr, beam: true, at(_, o) { o.camber = o.toe = o.out = 0; o.slope = roll; return o; } });
const D = Math.PI / 180;
/** Lowered 40 mm with the pick-up points raised to suit and spacers on the steering arms, which is how owners cure its bump steer, as any S30 that is driven hard has been. The wheel sits further out than standard to fill the wide arches. */
export const FRONT = strut({ top: [17.9 * IN, (23.1 + 3.4) * IN], arm: [11.875 * IN, (2.31 + 3.4) * IN], len: 11.2 * IN, ball: 5.05 * IN, rim: .765 - (11.875 + 11.2) * IN + .004, tie: { inner: [12.125 * IN, 6.04 * IN], up: .433 * IN, ahead: 4.5 * IN } }, -1.6 * D, .04 * D, .96);
export const REAR = strut({ top: [17.6 * IN, 27.2 * IN], arm: [9.6 * IN, 5.55 * IN], len: 12.6 * IN, ball: 5.0 * IN, rim: .765 - (9.6 + 12.6) * IN + .004 }, -1.3 * D, -.10 * D, .97);
/** Kingpin and steering, factory figures: 12.17 deg lean, 2.92 deg caster raised to 7 with adjustable rods, as cars built to slide have, 33 deg of lock inside and 31.7 outside, 2.7 turns. Here the lock is opened up to 42 deg, the usual first change to a car that will be driven sideways. */
export const STEER = { caster: 7 * D, kingpin: 12.17 * D, lock: 42 * D, ratio: 2.7 * 180 / 33, trail: .0377, scrub: .022, ackermann: .0356, /** Everything that turns when the wheel turns, felt at the road wheels: kg m2, the drag of hands and joints, dry friction, and how fast a person can spin the rim (rad/s at the road wheels, about 1,400 degrees a second in the hands). */ inertia: 10.6, drag: 125, friction: 8, hands: 1.7, rest: 420 };
