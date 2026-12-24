/** The wind coast: the lie of the land and the first road through it. Everything is written as on a map: metres east and north of the middle. (In the world x runs to the west.) */
import { HALF, noise, type Layout, type Terrain } from './track'; import { clamp, smooth } from '../engine/math';
export const WIDE = 4096, ROAD = 6;
/** The shore, with the land on the right hand going down it: the cliffs in the east, the harbour bay, the spit with the lighthouse, the low south coast. */
export const SHORE: [number, number][] = [[1620, 2400], [1500, 2060], [1350, 1800], [1180, 1590], [1045, 1420], [1120, 1240], [1190, 1090], [1195, 930], [1215, 800], [1130, 640], [1072, 500], [1105, 340], [1160, 160], [1118, -20], [1062, -190], [1010, -330], [1120, -470], [1060, -660], [930, -830], [760, -950], [540, -1030], [330, -1150], [300, -1330], [470, -1470], [860, -1540], [1230, -1590], [1500, -1680], [1450, -1770], [1130, -1740], [700, -1710], [260, -1720], [-240, -1800], [-760, -1710], [-1240, -1800], [-1700, -1740], [-2400, -1780]];
/** Mountain crests: east, north, height, and how far their foot reaches. */
export const CRESTS: [number, number, number, number][][] = [
  [[-2300, 1650, 430, 760], [-1500, 1780, 520, 800], [-820, 1650, 455, 700], [-330, 1690, 330, 560], [90, 1600, 228, 460], [520, 1740, 335, 520], [1000, 1800, 300, 480], [1400, 1960, 190, 360]],
  [[-1800, 1700, 470, 700], [-1880, 900, 385, 640], [-1700, 200, 330, 600], [-1780, -500, 235, 560], [-1650, -1050, 130, 460]],
  [[640, 1010, 205, 330], [560, 640, 236, 360], [610, 240, 222, 340], [590, -160, 186, 330], [420, -560, 128, 330], [120, -820, 84, 300]] ];
/** The lake behind the dam: middle, half length and half width, water level. */
export const LAKE = { e: -860, n: 330, a: 520, b: 300, turn: .35, level: 96 };
/** Out over the pass, two hairpins, a rhythm of bends down through the pines beside the lake, under the ridge, then north along the cliffs and back up. East, north, radius, height of the road. */
const BENDS: [number, number, number, number][] = [
  [90, 1500, 150, 195], [-350, 1395, 25, 177], [30, 1235, 26, 157], [-410, 1090, 62, 139], [-300, 845, 96, 127], [-470, 625, 84, 119], [-285, 425, 78, 112], [-395, 215, 84, 107], [-215, 20, 92, 102], [-300, -205, 88, 96], [-60, -395, 118, 87], [270, -245, 150, 78], [960, -190, 112, 62], [1075, 170, 180, 60], [1000, 480, 170, 70], [1135, 830, 150, 88], [1085, 1120, 104, 106], [850, 1240, 100, 122], [610, 1205, 88, 138], [420, 1420, 104, 164] ];
/** The road goes under the ridge here, dead straight: metres east where it starts and ends, how far north it starts, and how much it gains north for each metre east. */
export const TUNNEL = { from: 440.3459, to: 693.5322, north: -231.4217, slope: .0797100 } as const;
export const under = (x: number, z: number) => { const c = Math.hypot(1, TUNNEL.slope), a = -x - TUNNEL.from, b = z - TUNNEL.north, s = (a + b * TUNNEL.slope) / c, l = (b - a * TUNNEL.slope) / c; return s > 0 && s < (TUNNEL.to - TUNNEL.from) * c && Math.abs(l) < 60; };
export const COAST: Layout = { id: 'coast', name: 'The wind coast', level: 'Open', about: 'Over the pass, down through the pines, under the ridge and back along the cliffs.', laps: 1, ease: [34, 14], corners: BENDS.map(([e, n, r]) => [-e, n, r]), rise: BENDS.map(b => b[3]), land: { file: 'land/coast.bin', wide: WIDE, half: ROAD, under, walled: (x, z) => walled(x, z), bore: [TUNNEL.from, TUNNEL.to] } };
/** The cutting on either side of it, where stone walls hold the ground up. */
export const walled = (x: number, z: number) => { const c = Math.hypot(1, TUNNEL.slope), a = -x - TUNNEL.from, b = z - TUNNEL.north, s = (a + b * TUNNEL.slope) / c, L = (TUNNEL.to - TUNNEL.from) * c; return Math.abs((b - a * TUNNEL.slope) / c) < 40 && ((s > -68 && s <= 0) || (s >= L && s < L + 68)); };
/** Heights are kept in steps of about a centimetre, from 100 m below the sea to 600 m above it. */
export const DEEP = 100, STEP = 700 / 65535;
/** Undoes what tools/land.ts did: differences back to heights in metres. */
export function heights(raw: Uint8Array) { const M = WIDE / 2 + 1, q = new Uint16Array(M * M), h = new Float32Array(M * M); for (let j = 0, k = 0; j < M; j++) for (let i = 0; i < M; i++, k++) { const v = raw[k] << 8 | raw[M * M + k], d = v >> 1 ^ -(v & 1), a = i ? q[k - 1] : 0, b = j ? q[k - M] : 0; q[k] = d + (i && j ? a + b - q[k - M - 1] : i ? a : b); h[k] = q[k] * STEP - DEEP; } return h; }
/** Where the trees stand: close together in the hollows and by the lake, single and small near the tree line, bent low or missing on the windy edge of the cliffs. */
export function woods(g: Terrain, R: () => number, plant: (x: number, z: number, size: number, deep: boolean, /** 0 to 1: how likely it is a pine of the cliffs rather than a spruce. */ wind: number) => void) {
  const A = WIDE / 2 - 24, S = 11.5; for (let z = -A; z < A; z += S) for (let x = -A; x < A; x += S) { const X = x + (R() - .5) * S * .9, Z = z + (R() - .5) * S * .9, r1 = R(), r2 = R(), h = g.height(X, Z), d = g.roadDistance(X, Z); if (h < 4 || d < HALF + 6.5 || (h < LAKE.level + 1.2 && Math.hypot(-X - LAKE.e, Z - LAKE.n) < 700)) continue;
    const sx = g.height(X + 3, Z) - g.height(X - 3, Z), sz = g.height(X, Z + 3) - g.height(X, Z - 3), steep = Math.hypot(sx, sz) / 6; if (steep > 1.05) continue; const sea = Math.min(g.height(X - 38, Z), g.height(X - 24, Z - 24), g.height(X, Z - 40)) < 1, high = smooth(330, 190, h + 40 * noise(X / 120, Z / 120)), east = smooth(620, 1000, -X) * smooth(-900, -500, Z), thick = clamp(.62 + 1.1 * noise(X / 230 + 7, Z / 230) + .5 * noise(X / 70, Z / 70 + 5), 0, 1); const p = thick * high * (1 - .82 * east) * (sea ? .12 : 1) * (d < 26 ? .8 : 1); if (r1 > p) continue; plant(X, Z, (.82 + .4 * r2) * (.6 + .4 * high) * (sea ? .55 : 1), thick > .5 && d > 30, clamp(east * .85 + (sea ? .5 : 0) + smooth(210, 320, h) * .3, .03, 1)); }
}
