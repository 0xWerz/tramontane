/** Everything that stands beside the coast road and is not land, wall or wreck: the people, the bus shelter, the road sign, the rag on its post, the barrier, the lighthouse.
 * One file of models (tools/things/pack.py), one short list of what stands where. The story moves the list; nothing here moves by itself. */
export interface Model { name: string; v: number; i: number; t: number; /** Its points are stored as shares of this many metres. */ size: number; c: [number, number, number]; r: number; tall: number }
export interface Thing { model: string; x: number; y: number; z: number; /** Which way its front looks, as atan2(x, z). */ yaw: number; /** Leaning forwards and to the side, in radians. */ pitch?: number; roll?: number; scale?: number;
  /** People: how far the head has turned, whose clothes, for how long they have stood here (0 to 1). Sign, shelter and barrier: which writing, how far the pole is up. Rag: how hard the wind pulls. Lighthouse: how many windows are lit, how bright the lamp burns, where the lens stands. */ a?: number; b?: number; c?: number;
  hidden?: boolean; /** Sitting in a car: only what is above the seat. */ sit?: boolean; /** Too small to matter beyond this many metres. */ far?: number }
const STRIDE = 64, MOST = 144;
export class Things {
  readonly list: Thing[] = []; /** Goes up whenever something was moved, so that shadows can follow. */ version = 0; readonly at = new Map<string, Model>(); readonly vb: GPUBuffer; readonly ib: GPUBuffer; readonly nb: GPUBuffer; private data = new Float32Array(MOST * STRIDE / 4); private d: GPUDevice;
  constructor(d: GPUDevice, bin: { head: { points: number; tris: number; list: Model[] }; buf: ArrayBuffer; at: number }) {
    this.d = d; const h = bin.head, up = (at: number, n: number, usage: number) => { const b = d.createBuffer({ size: n, usage: usage | GPUBufferUsage.COPY_DST }); d.queue.writeBuffer(b, 0, bin.buf, at, n); return b; }; this.vb = up(bin.at, h.points * 20, GPUBufferUsage.VERTEX); this.ib = up(bin.at + h.points * 20, h.tris * 4, GPUBufferUsage.INDEX); this.nb = d.createBuffer({ size: MOST * STRIDE, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST }); for (const q of h.list) this.at.set(q.name, q); }
  add(q: Thing) { this.list.push(q); this.version++; return q; }
  drop(q: Thing) { const i = this.list.indexOf(q); if (i >= 0) { this.list.splice(i, 1); this.version++; } }
  /** Where the middle of one of them is, and how far it reaches. */
  ball(q: Thing): [number, number, number, number] { const m = this.at.get(q.model)!, s = q.scale ?? 1, c = Math.cos(q.yaw), n = Math.sin(q.yaw); return [q.x + (m.c[0] * c + m.c[2] * n) * s, q.y + m.c[1] * s, q.z + (-m.c[0] * n + m.c[2] * c) * s, m.r * s + (q.pitch || q.roll ? 1 : .1)]; }
  /** Once a frame, before anything is drawn. */
  send() {
    const n = Math.min(MOST, this.list.length), f = this.data; for (let i = 0; i < n; i++) { const q = this.list[i], m = this.at.get(q.model)!, k = m.size * (q.scale ?? 1), cy = Math.cos(q.yaw), sy = Math.sin(q.yaw), cp = Math.cos(q.pitch ?? 0), sp = Math.sin(q.pitch ?? 0), cr = Math.cos(q.roll ?? 0), sr = Math.sin(q.roll ?? 0), o = i * STRIDE / 4;
      /* roll about its own z, then pitch about its x, then yaw about the upright */ const X = [cr, sr * cp, sr * sp], Y = [-sr, cr * cp, cr * sp], Z = [0, -sp, cp], w = (a: number[]) => [a[0] * cy + a[2] * sy, a[1], -a[0] * sy + a[2] * cy], x = w(X), y = w(Y), z = w(Z), p = [q.x, q.y, q.z]; for (let r = 0; r < 3; r++) f.set([x[r] * k, y[r] * k, z[r] * k, p[r]], o + r * 4);
      f.set([m.name === 'rag' ? 3 : m.name === 'barrier' ? 2 : m.name === 'light' ? 4 : m.tall < 2 && m.name !== 'sign' && m.name !== 'shelter' ? q.sit ? 1.5 : /worker|nurse|child/.test(m.name) ? 1 : 1.25 : 0, q.a ?? 0, q.b ?? 0, q.c ?? 0], o + 12); }
    if (n) this.d.queue.writeBuffer(this.nb, 0, f, 0, n * STRIDE / 4); return n; }
  bind(r: GPURenderPassEncoder) { r.setVertexBuffer(0, this.vb); r.setVertexBuffer(1, this.nb); r.setIndexBuffer(this.ib, 'uint32'); }
  draw(r: GPURenderPassEncoder, i: number) { const q = this.at.get(this.list[i]?.model); if (q) r.drawIndexed(q.t, 1, q.i, q.v, i); return q ? q.t / 3 : 0; }
}
const at = (shaderLocation: number, offset: number, format: GPUVertexFormat) => ({ shaderLocation, offset, format });
export const THING_LAYOUT: GPUVertexBufferLayout[] = [{ arrayStride: 20, attributes: [at(0, 0, 'snorm16x4'), at(1, 8, 'snorm8x4'), at(2, 12, 'unorm16x2'), at(3, 16, 'uint8x4')] }, { arrayStride: STRIDE, stepMode: 'instance', attributes: [at(4, 0, 'float32x4'), at(5, 16, 'float32x4'), at(6, 32, 'float32x4'), at(7, 48, 'float32x4')] }];
