/**
 * A 225/50 R15 sticky road tyre. Forces follow Pacejka's Magic Formula with combined slip; the shape factors are those of the example tyre in his book "Tire and Vehicle Dynamics",
 * with grip and stiffness scaled up for a wider, softer tyre. On top of that: the tread heats and cools, pressure follows the heat, and rubber wears.
 * Angles in radians, forces in newtons, temperatures in Celsius. Positive slip angle pushes the tyre to its left.
 */
const { sin, cos, atan, abs, max, min, exp, hypot, sign } = Math, F0 = 4000;
export type Rubber = typeof TYRE; export const TYRE = { radius: .3068, muX: 1.24, muY: 1.20, loadX: -.085, loadY: -.115, kx: 25, ky: 25, peakLoad: 1.75, camberStiff: .85, relax: .46, relaxX: .20, trail: .034, spring: 235000, damper: 420, rolling: .0125, cold: 1.85, best: 82, inertia: 1.05, /** Grip on grass and loose ground against its own on tarmac. */ loose: .74 };
export interface Tyre { /** Slip the rubber has actually built up, which lags behind what the wheel is doing. */ k: number; a: number; /** Tread and carcass temperature, pressure in bar, wear 0 to 1. */ surface: number; core: number; bar: number; wear: number; /** Results of the last call: along, across, self-aligning moment, share of grip in use, sliding speed. */ fx: number; fy: number; mz: number; use: number; slide: number; grip: number }
export const tyre = (warm = 62, T: Rubber = TYRE): Tyre => ({ k: 0, a: 0, surface: warm, core: warm, bar: T.cold, wear: 0, fx: 0, fy: 0, mz: 0, use: 0, slide: 0, grip: 1 });
/** Rubber is hard when cold, best in its window, greasy beyond it. */
export const heat = (t: number, best = TYRE.best) => { const d = t - best; return d < 0 ? 1 - .20 * (1 - exp(-((d / 46) ** 2))) : 1 - .34 * (1 - exp(-((d / 58) ** 2))); };
const mf = (x: number, B: number, C: number, E: number) => { const b = B * x; return sin(C * atan(b - E * (b - atan(b)))); };
/**
 * One slice of time. `vx`: speed of the ground along the wheel. `vy`: across it, positive to the left. `roll`: tread speed. `camber`: lean, positive towards the left.
 * `road`: grip of the surface against dry tarmac. `soft`: how much the ground itself gives way, 0 to 1.
 */
export function push(T: Rubber, t: Tyre, dt: number, load: number, vx: number, vy: number, roll: number, camber: number, road: number, soft: number) {
  const v = abs(vx), n = load / F0; if (load < 30) { t.fx = t.fy = t.mz = t.use = t.slide = 0; t.k *= 1 - min(1, 9 * dt); t.a *= 1 - min(1, 9 * dt); cool(T, t, dt, v, 0, 0, 0); return t; }
  // Slip builds over a rolled distance. Written as a spring that the road winds up, this also stands still properly, where slip by itself has no meaning.
  const la = T.relax * (.45 + .55 * n), lk = T.relaxX * (.6 + .4 * n), ref = max(v, .02); t.a += (-vy - ref * t.a) * min(dt / la, 1 / ref); t.k += ((roll - vx) - ref * t.k) * min(dt / lk, 1 / ref); t.a = max(-2.5, min(2.5, t.a)); t.k = max(-2.5, min(2.5, t.k)); const calm = .018 / (1 + v / 3), k = t.k + (roll - vx) * calm, a = atan(t.a - vy * calm);
  const p = t.bar / 2.2, press = 1 - .55 * (p - 1) ** 2, g = t.grip = heat(t.surface, T.best) * press * (1 - .12 * t.wear) * road, lean = camber, mx = T.muX * (1 + T.loadX * (n - 1)) * g, my = T.muY * (1 + T.loadY * (n - 1)) * (1 - 2.2 * lean * lean) * g, give = 1 - .55 * soft, warm = 1.06 - .0012 * max(t.core - 30, 0);
  const Cx = 1.62, Cy = 1.40, Kx = T.kx * load * exp(.10 * (1 - n)) * give * warm, Ky = T.ky * F0 * sin(2 * atan(n / T.peakLoad)) * (.75 + .25 * p) * give * warm, Dx = mx * load, Dy = my * load, tilt = lean * T.camberStiff * load / max(Ky, 1); // a leaning tyre pulls towards the lean
  const ax = a + tilt, fx0 = Dx * mf(k, Kx / (Cx * Dx), Cx, .12), fy0 = Dy * mf(ax, Ky / (Cy * Dy), Cy, -.10); // each direction by itself
  const Bx = 12.35 * cos(atan(10.77 * k)), By = 6.46 * cos(atan(4.196 * a)), gx = cos(1.092 * atan(Bx * a)), gy = cos(1.081 * atan(By * k)); let fx = fx0 * max(gx, 0), fy = fy0 * max(gy, 0);
  // Deep slides: rubber that is fully sliding pushes straight against the direction it slides in, whatever the curves say
  const sx = roll - vx, sy = -vy, sl = hypot(sx, sy), deep = min(1, max(0, (hypot(k * 4.2, a * 2.3) - 1) / 1.5)), w = deep * deep * (3 - 2 * deep); if (w > 0 && sl > .05) { const m = .5 * (mx + my) * .84 * load; fx += (m * sx / sl - fx) * w; fy += (m * sy / sl - fy) * w; }
  const drag = T.rolling * load * (1 + v * v * .00028) * (1 + 5 * soft) * sign(vx) * min(1, v / .5); t.fx = fx - drag; t.fy = fy; t.slide = sl; t.use = hypot(k * Kx / max(Dx, 1) / 2.35, ax * Ky / max(Dy, 1) / 1.95);
  const part = max(0, 1 - abs(ax) * Ky / (3.1 * max(Dy, 1))); t.mz = -fy * T.trail * Math.sqrt(max(n, .05)) * part * part * cos(a); // the push acts behind the middle of the footprint, until the footprint slides
  cool(T, t, dt, v, (abs(fx * sx) + abs(fy * sy)) * (1 - .55 * soft), load, road); return t;
}
/** Heat: sliding warms the tread, flexing warms the carcass, air and road carry it away. Two layers, as in the lumped versions of the published thermal models. */
function cool(T: Rubber, t: Tyre, dt: number, v: number, power: number, load: number, road: number) {
  const air = 22, h = 14 + 5.2 * Math.sqrt(v), inner = (t.surface - t.core) * 62, flex = load * v * .0042; t.surface += (power * .42 - (t.surface - air) * h * .62 - (t.surface - 30) * (load > 0 ? 9 + 1.6 * Math.sqrt(v) : 0) - inner) / 2600 * dt; t.core += (inner + flex - (t.core - air) * (5 + .9 * Math.sqrt(v))) / 11500 * dt; t.bar = (T.cold + 1.013) * (t.core + 273) / 295 - 1.013; t.wear = min(1, t.wear + power * road * dt * 2.2e-9 * (t.surface > 110 ? 1 + (t.surface - 110) * .05 : 1));
}
