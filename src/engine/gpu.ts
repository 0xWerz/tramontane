// Device setup and GPU pass timing. Nothing here allocates after start-up except the async readback.
const WANTED: GPUFeatureName[] = ['timestamp-query', 'shader-f16', 'rg11b10ufloat-renderable', 'float32-filterable',
  'indirect-first-instance', 'texture-compression-astc', 'texture-compression-bc'];

/** Which graphics card this is and the first thing it refused, for the message shown when the game cannot start. Nothing is sent anywhere. */
export const card = { name: '', first: '' };
export interface Gpu {
  device: GPUDevice; queue: GPUQueue; canvas: HTMLCanvasElement; context: GPUCanvasContext; format: GPUTextureFormat;
  has(f: GPUFeatureName): boolean; profiler: Profiler; /** The chip draws a picture tile by tile in its own small memory: Apple's, and those in phones. */ tiled: boolean;
}

export async function initGpu(canvas: HTMLCanvasElement, onLost: (why: string) => void): Promise<Gpu> {
  if (!navigator.gpu) throw new Error('This browser has no WebGPU. Use a recent Chrome, Edge or Safari.');
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw new Error('No WebGPU-capable graphics adapter was found.');
  const L = adapter.limits, I = adapter.info; card.name = [I?.vendor, I?.architecture, I?.description].filter(Boolean).join(' ') || 'unknown';
  const device = await adapter.requestDevice({
    requiredFeatures: WANTED.filter(f => adapter.features.has(f)),
    requiredLimits: {
      maxBufferSize: Math.min(L.maxBufferSize, 1 << 30),
      maxStorageBufferBindingSize: Math.min(L.maxStorageBufferBindingSize, 1 << 30),
      // Nothing else is asked for on purpose, however much this card could do. The rest stays at what every card has, so that a shader too big for a small laptop fails here as well, and not only on a friend's computer.
    },
  });
  device.lost.then(i => { if (i.reason !== 'destroyed') onLost(i.message); });
  device.addEventListener('uncapturederror', e => { const s = (e as GPUUncapturedErrorEvent).error.message; card.first ||= s; console.error('[gpu]', s); });
  const context = canvas.getContext('webgpu') as GPUCanvasContext;
  const format = navigator.gpu.getPreferredCanvasFormat();
  context.configure({ device, format, alphaMode: 'opaque' });
  return { device, queue: device.queue, canvas, context, format, has: f => device.features.has(f), profiler: new Profiler(device), tiled: /^(apple|arm|qualcomm|img-tec|broadcom)/.test(I?.vendor ?? '') };
}

/** Compiles WGSL and fails loudly with the offending source line, rather than leaving a blank screen. */
export async function shader(device: GPUDevice, label: string, code: string): Promise<GPUShaderModule> {
  const module = device.createShaderModule({ label, code });
  const errors = (await module.getCompilationInfo()).messages.filter(m => m.type === 'error');
  if (errors.length) {
    const lines = code.split('\n');
    throw new Error(errors.map(m => `${label}:${m.lineNum}:${m.linePos} ${m.message}\n  > ${lines[m.lineNum - 1]?.trim()}`).join('\n'));
  }
  return module;
}

const MAX_PASSES = 48;
/** Per-pass GPU milliseconds from hardware timestamps, smoothed, with no stall: readback buffers rotate. */
export class Profiler {
  readonly ms = new Map<string, number>(); /** Milliseconds from the first pass starting to the last one ending, smoothed. */ span = 0;
  /** Told of every frame's own times, for measuring: which passes, their milliseconds, and the whole of it. */ tap: ((names: string[], ms: number[], all: number) => void) | null = null;
  private set: GPUQuerySet | null = null;
  private resolve!: GPUBuffer;
  private ring: { buf: GPUBuffer; busy: boolean; names: string[] }[] = [];
  private names: string[] = [];

  constructor(device: GPUDevice) {
    if (!device.features.has('timestamp-query')) return;
    this.set = device.createQuerySet({ type: 'timestamp', count: MAX_PASSES * 2 });
    this.resolve = device.createBuffer({ size: MAX_PASSES * 16, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC });
    for (let i = 0; i < 4; i++)
      this.ring.push({ buf: device.createBuffer({ size: MAX_PASSES * 16, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ }), busy: false, names: [] });
  }
  /** Pass the result as `timestampWrites` on a render or compute pass. */
  time(name: string): GPURenderPassTimestampWrites | undefined {
    if (!this.set || this.names.length >= MAX_PASSES) return undefined;
    const i = this.names.push(name) - 1;
    return { querySet: this.set, beginningOfPassWriteIndex: i * 2, endOfPassWriteIndex: i * 2 + 1 };
  }
  /** Call once before finishing the frame's encoder; invoke the returned function after submit. */
  end(enc: GPUCommandEncoder): () => void {
    const names = this.names; this.names = [];
    const slot = this.ring.find(s => !s.busy);
    if (!this.set || !slot || !names.length) return () => {};
    const bytes = names.length * 16;
    enc.resolveQuerySet(this.set, 0, names.length * 2, this.resolve, 0);
    enc.copyBufferToBuffer(this.resolve, 0, slot.buf, 0, bytes);
    slot.busy = true; slot.names = names;
    return () => void slot.buf.mapAsync(GPUMapMode.READ, 0, bytes).then(() => {
      const t = new BigUint64Array(slot.buf.getMappedRange(0, bytes));
      let lo = t[0], hi = t[1]; for (let i = 0; i < slot.names.length; i++) { if (t[i * 2] < lo) lo = t[i * 2]; if (t[i * 2 + 1] > hi) hi = t[i * 2 + 1]; } const all = Number(hi - lo) / 1e6; if (all > 0 && all < 400) this.span = this.span ? this.span + (all - this.span) * .12 : all;
      this.tap?.(slot.names, slot.names.map((_, i) => Number(t[i * 2 + 1] - t[i * 2]) / 1e6), all);
      slot.names.forEach((n, i) => {
        const ms = Number(t[i * 2 + 1] - t[i * 2]) / 1e6, old = this.ms.get(n);
        if (ms >= 0 && ms < 1000) this.ms.set(n, old === undefined ? ms : old + (ms - old) * 0.1);
      });
      slot.buf.unmap(); slot.busy = false;
    }, () => { slot.busy = false; });
  }
}
