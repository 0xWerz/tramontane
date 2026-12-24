/** The farmland pattern: irregular plots, each with its own crop and its own direction of work. One source of truth, computed here and handed to the GPU as a picture. */
import type { Terrain } from './track'; import { CELLS, noise, SIZE } from './track';
export const enum Crop { Meadow, Pasture, Hay, Wheat, Green, Earth, Wood, Heath }
const S = 172, hash = (x: number, z: number, k: number) => { let h = Math.imul(x + 311 * k, 374761393) ^ Math.imul(z - 97 * k, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
/** Result of the last lookup: distance to the nearest boundary, direction towards it, and which two plots meet there. */
export const at = { d: 0, gx: 0, gz: 0, cx: 0, cz: 0, nx: 0, nz: 0 };
export function plot(X: number, Z: number) {
  const x = (X + 9 * Math.sin(Z * .013 + 1.3) + 4 * Math.sin(Z * .041)) / S, z = (Z + 9 * Math.sin(X * .015 + .4) + 4 * Math.sin(X * .037 + 2)) / S, ix = Math.floor(x), iz = Math.floor(z); let bd = 9, bx = 0, bz = 0, mx = 0, mz = 0;
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const rx = ix + i + .12 + .76 * hash(ix + i, iz + j, 1) - x, rz = iz + j + .12 + .76 * hash(ix + i, iz + j, 2) - z, d = rx * rx + rz * rz; if (d < bd) { bd = d; bx = ix + i; bz = iz + j; mx = rx; mz = rz; } }
  let e = 9; for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) { const qx = bx + i, qz = bz + j; if (!i && !j) continue; const rx = qx + .12 + .76 * hash(qx, qz, 1) - x, rz = qz + .12 + .76 * hash(qx, qz, 2) - z, ux = rx - mx, uz = rz - mz, l = Math.hypot(ux, uz); const d = ((mx + rx) * .5 * ux + (mz + rz) * .5 * uz) / l; if (d < e) { e = d; at.gx = ux / l; at.gz = uz / l; at.nx = qx; at.nz = qz; } }
  at.d = e * S; at.cx = bx; at.cz = bz; return at;
}
const known = new WeakMap<Terrain, Map<string, Crop>>();
export function cropOf(g: Terrain, cx: number, cz: number): Crop {
  let crops = known.get(g); if (!crops) known.set(g, crops = new Map()); const k = `${cx},${cz}`, had = crops.get(k); if (had !== undefined) return had; const x = (cx + .12 + .76 * hash(cx, cz, 1)) * S, z = (cz + .12 + .76 * hash(cx, cz, 2)) * S, q = hash(cx, cz, 3), far = g.roadDistance(x, z) > 60, high = g.height(x, z) > 24;
  const c = far && q < (high ? .34 : .13) ? Crop.Wood : q < .34 ? Crop.Pasture : q < .50 ? Crop.Meadow : q < .63 ? Crop.Hay : q < .80 ? Crop.Wheat : q < .92 ? Crop.Green : Crop.Earth; crops.set(k, c); return c;
}
type Shade = { x: number; z: number; r: number; k: number }[];
/** How much of the sky every spot still sees between the trees. */
function shadeOver(sky: Float32Array, shade: Shade) { const W = CELLS, C = SIZE / CELLS;
  for (const s of shade) { const R = s.r * 1.9, x0 = Math.max(0, Math.floor((s.x - R + SIZE / 2) / C)), x1 = Math.min(W - 1, Math.ceil((s.x + R + SIZE / 2) / C)), z0 = Math.max(0, Math.floor((s.z - R + SIZE / 2) / C)), z1 = Math.min(W - 1, Math.ceil((s.z + R + SIZE / 2) / C)); for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) { const d = Math.hypot((x + .5) * C - SIZE / 2 - s.x, (z + .5) * C - SIZE / 2 - s.z) / R; if (d < 1) sky[z * W + x] *= 1 - s.k * (1 - d * d) ** 2; } }
}
/** The same picture for wild land, which has no plots: only how steep, how high and how wooded it is decides what grows. red: how far under trees, green: what the wheels and ears should take it for, blue: how much is heath, alpha: sky, as below. */
export function wildMap(g: Terrain, shade: Shade) {
  const W = CELLS, a = new Uint8Array(W * W * 4), sky = new Float32Array(W * W).fill(1); shadeOver(sky, shade); const under = new Float32Array(W * W); for (const s of shade) { const i = Math.floor((s.x + SIZE / 2) / 2), j = Math.floor((s.z + SIZE / 2) / 2); for (let z = -4; z <= 4; z++) for (let x = -4; x <= 4; x++) { const X = i + x, Z = j + z; if (X >= 0 && Z >= 0 && X < W && Z < W) under[Z * W + X] += Math.exp(-(x * x + z * z) / 9); } }
  for (let z = 0, i = 0; z < W; z++) for (let x = 0; x < W; x++, i += 4) { const c = z * (W + 1) + x, h = g.h[c], steep = Math.hypot(g.h[c + 1] - h, g.h[c + W + 1] - h) / 2, X = (x + .5) * 2 - SIZE / 2, Z = (z + .5) * 2 - SIZE / 2, bare = h + 60 * noise(X / 90, Z / 90) + steep * 150; const wood = Math.min(1, under[z * W + x] * .75), heath = Math.max(Math.min(1, Math.max(0, (bare - 150) / 160)), h < 14 ? .9 : 0, Math.min(1, Math.max(0, noise(X / 60 + 3, Z / 60) * 1.6 + .35))); a[i] = wood * 255; a[i + 1] = (wood > .6 ? Crop.Wood : heath > .5 ? Crop.Heath : Crop.Meadow) * 32 + 16; a[i + 2] = heath * 255; a[i + 3] = Math.max(.12, sky[z * W + x]) * 255; } return a;
}
/** red: distance to the boundary, green: crop, blue: direction of work, alpha: how much sky the ground can see. */
export function fieldMap(g: Terrain, shade: { x: number; z: number; r: number; k: number }[]) {
  const W = CELLS, C = SIZE / CELLS, a = new Uint8Array(W * W * 4), sky = new Float32Array(W * W).fill(1);
  shadeOver(sky, shade);
  for (let z = 0, i = 0; z < W; z++) for (let x = 0; x < W; x++, i += 4) { plot((x + .5) * C - SIZE / 2, (z + .5) * C - SIZE / 2); a[i] = Math.min(255, at.d * 6); a[i + 1] = cropOf(g, at.cx, at.cz) * 32 + 16; a[i + 2] = hash(at.cx, at.cz, 4) * 255; a[i + 3] = Math.max(.12, sky[z * W + x]) * 255; } return a;
}
/** Walks every boundary and reports points along it about `gap` metres apart. */
export function boundaries(gap: number, rnd: () => number, f: (x: number, z: number, yaw: number, pair: number) => void) { const n = Math.floor(1960 / gap); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = -980 + (i + rnd() * .3) * gap, z = -980 + (j + rnd() * .3) * gap; plot(x, z); if (at.d > gap * .5) continue; const a = hash(at.cx + at.nx, at.cz + at.nz, 5); if (at.cx > at.nx || (at.cx === at.nx && at.cz > at.nz)) continue; f(x + at.gx * at.d, z + at.gz * at.d, Math.atan2(at.gx, at.gz), a); } }
export const woodAt = (g: Terrain, x: number, z: number) => { plot(x, z); return cropOf(g, at.cx, at.cz) === Crop.Wood && at.d > 2.5; };
