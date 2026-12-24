/**
 * Models are long tables of numbers, and gzip finds little to save in them as they lie. Put each column of the table together and keep only the change from row to row, and a third less is left to download.
 * Nothing is lost: what comes out is what went in, byte for byte. The build does it (vite.config.ts), the game undoes it (assets.ts).
 * Layout: magic, length, then for each block of 256 KB one byte saying how it was done, then the blocks.
 */
const MAGIC = 0x31544c50, BLOCK = 1 << 18, WAYS = [0, 4, 24, 28, 1, 20] /* bytes in a row of the table; 0 = left alone, 1 = whole 32-bit numbers, as in lists of corners */;
function lay(a: Uint8Array, way: number) {
  const s = WAYS[way], o = new Uint8Array(a.length); if (!s) { o.set(a); return o; } let k = 0;
  if (s === 1) { const n = a.length >> 2; let was = 0; for (let i = 0; i < n; i++) { const w = a[i * 4] | a[i * 4 + 1] << 8 | a[i * 4 + 2] << 16 | a[i * 4 + 3] << 24, d = (w - was) | 0, z = d << 1 ^ d >> 31; was = w; for (let c = 0; c < 4; c++) o[c * n + i] = z >>> c * 8; } o.set(a.subarray(n * 4), n * 4); return o; }
  const n = Math.floor(a.length / s); for (let c = 0; c < s; c++) { let was = 0; for (let i = 0; i < n; i++) { const v = a[i * s + c]; o[k++] = v - was; was = v; } } o.set(a.subarray(k), k); return o;
}
export function plait(a: Uint8Array, cost: (b: Uint8Array) => number) {
  const n = Math.ceil(a.length / BLOCK), at = 8 + n, o = new Uint8Array(at + a.length), h = new DataView(o.buffer); h.setUint32(0, MAGIC, true); h.setUint32(4, a.length, true);
  for (let b = 0; b < n; b++) { const q = a.subarray(b * BLOCK, (b + 1) * BLOCK), all = WAYS.map((_, w) => lay(q, w)), c = all.map(cost), w = c.indexOf(Math.min(...c)); o[8 + b] = w; o.set(all[w], at + b * BLOCK); } return o;
}
/** Gives back the plain table, or what it was given if that was plain already. */
export function unplait(buf: ArrayBuffer): ArrayBuffer {
  const h = new DataView(buf); if (buf.byteLength < 8 || h.getUint32(0, true) !== MAGIC) return buf; const len = h.getUint32(4, true), n = Math.ceil(len / BLOCK), a = new Uint8Array(buf), o = new Uint8Array(len);
  for (let b = 0, k = 8 + n; b < n; b++) { const to = b * BLOCK, size = Math.min(BLOCK, len - to), s = WAYS[a[8 + b]], end = k + size; if (!s) { o.set(a.subarray(k, end), to); k = end; continue; }
    if (s === 1) { const m = size >> 2; let w = 0; for (let i = 0; i < m; i++) { const z = a[k + i] | a[k + m + i] << 8 | a[k + 2 * m + i] << 16 | a[k + 3 * m + i] << 24; w = (w + (z >>> 1 ^ -(z & 1))) | 0; const j = to + i * 4; o[j] = w; o[j + 1] = w >> 8; o[j + 2] = w >> 16; o[j + 3] = w >> 24; } o.set(a.subarray(k + m * 4, end), to + m * 4); k = end; continue; }
    const m = Math.floor(size / s); for (let c = 0; c < s; c++) { let v = 0; for (let j = to + c, e = to + m * s; j < e; j += s) o[j] = v = v + a[k++] & 255; } o.set(a.subarray(k, end), to + m * s); k = end; }
  return o.buffer;
}
