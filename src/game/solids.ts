/** Everything in the valley a car can run into, filed by 8 m square so looking around costs next to nothing. */
export type Kind = 'tree' | 'hedge' | 'wall' | 'pole' | 'house';
/** Round things have a radius. Buildings have half sizes and a heading instead. `id` says which hedge, or which stretch of wall. */
export interface Solid { kind: Kind; x: number; z: number; r: number; id: number; yaw?: number; hw?: number; hd?: number; gone?: number; /** Where it ends upwards, for things that stand below other ground. */ top?: number; /** Where it starts, for things that stand above other ground: a tree on the hill over a tunnel. */ foot?: number }
const C = 8, key = (i: number, j: number) => (i + 512) * 1024 + j + 512;
export class Solids {
  private grid = new Map<number, Solid[]>(); private out: Solid[] = []; private at = NaN; readonly all: Solid[] = [];
  add(s: Solid) { this.all.push(s); const e = s.hw ? Math.hypot(s.hw, s.hd!) : s.r; for (let i = Math.floor((s.x - e) / C); i <= Math.floor((s.x + e) / C); i++) for (let j = Math.floor((s.z - e) / C); j <= Math.floor((s.z + e) / C); j++) { const k = key(i, j), q = this.grid.get(k); if (q) q.push(s); else this.grid.set(k, [s]); } }
  /** Whatever stands within reach of a car at x, z. The list is reused, so read it at once. */
  near(x: number, z: number) { const i = Math.floor(x / C), j = Math.floor(z / C), k = key(i, j); if (k === this.at) return this.out; this.at = k; const o = new Set<Solid>(); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const s of this.grid.get(key(i + a, j + b)) ?? []) o.add(s); return this.out = [...o]; }
}
