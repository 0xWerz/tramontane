import type { Car } from './car';
/** What a car has been through, kept from one drive to the next: how far it has come, the mud and dust on it, the insects on its nose, the marks of flying stones, and the bloom of rust that settles on bare brake discs while it stands. Rain washes it. */
interface Kept { v: 1; km: number; mud: number; film: number; bugs: number; chips: number; at: number }
interface Look { wear: number[]; used: number[]; hot: number[]; warm: number[] }
const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
export class Worn {
  km = 0; bugs = 0; chips = .10; rust = .45; private last = 0; private mark = 0; private readonly key: string;
  constructor(id: string, private car: Car, private R: Look, private on: () => boolean) {
    this.key = 'tr.used.' + id; try { const k = JSON.parse(localStorage.getItem(this.key) ?? 'null') as Kept | null; if (k?.v === 1) { this.km = k.km; this.bugs = k.bugs; this.chips = k.chips; R.wear = [k.mud, k.film]; this.rust = 1 - Math.exp(-Math.max(0, Date.now() - k.at) / 3.6e6 / 9); /* half a night outdoors is enough to turn a disc orange */ } } catch { /* a car with no past */ }
    addEventListener('pagehide', () => this.keep());
  }
  private keep() { if (this.km === this.mark) return; this.mark = this.km; const [mud, film] = this.R.wear, k: Kept = { v: 1, km: this.km, mud, film, bugs: this.bugs, chips: this.chips, at: Date.now() }; try { localStorage.setItem(this.key, JSON.stringify(k)); } catch { /* storage is full or forbidden */ } }
  /** rain: 0 to 1. flies: how many insects are in the air, most on a warm evening. brake: the pedal. rev: how hard the engine is working, 0 to 1. */
  update(dt: number, rain: number, flies: number, brake: number, rev: number) {
    if (dt <= 0) return; const { car: c, R } = this, v = c.speed; this.km += v * dt / 1000;
    if (!this.on()) { this.bugs = 0; R.used.fill(0); } else {
      const W = R.wear; W[0] = clamp(W[0] - dt * rain * (.0022 + v * .00012), 0, 1); W[1] = clamp(W[1] - dt * rain * (.006 + v * .0003), 0, 1);
      this.bugs = clamp(this.bugs + dt * (flies * (1 - rain) * (v / 30) ** 2 / 700 - rain * .0025), 0, 1); const loose = c.wheels.reduce((s, w) => s + w.grass, 0) / 4; this.chips = clamp(this.chips + dt * v * (4e-7 + loose * 6e-6), 0, 1);
      this.rust *= Math.exp(-dt * brake * v * .09); R.used[0] = this.bugs; R.used[1] = this.chips; R.used[2] = this.rust; }
    c.wheels.forEach((w, i) => R.hot[i] = w.off ? 0 : w.disc); // for the glow of the discs
    // hot gas from the pipes: seen while it hangs about, torn away once the car is moving
    const want = (.25 + .75 * rev) / (1 + (v / 9) ** 2); R.warm[3] += (want - R.warm[3]) * Math.min(1, dt * (want > R.warm[3] ? 3 : .8)); if ((this.last += dt) > 15) { this.last = 0; this.keep(); }
  }
}
