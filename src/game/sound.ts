import { asset } from '../engine/assets'; import { clamp, lerp, smooth } from '../engine/math'; import type { Car } from './car'; import type { Solids } from './solids';
/** What the sound needs to know about the valley: what stands where. */
export interface Place { solids: Solids; trees: { x: number; z: number; r: number }[]; farms: { x: number; z: number }[]; church: { x: number; z: number } }
/** Where the listener is and which way they face (the camera), on the ground plane. */
export interface Ear { x: number; z: number; fx: number; fz: number }
/** Another car to be heard. */
export interface Other { x: number; z: number; vx: number; vz: number; rpm: number; slide: number }
const LOOPS = ['road', 'wind', 'grass', 'slide', 'howl', 'birds', 'wheat', 'trees', 'air', 'hens'], SHOTS = ['pop0', 'pop1', 'pop2', 'thump', 'pass0', 'pass1', 'nitro', 'wall0', 'wall1', 'hedge0', 'hedge1', 'crash0', 'crash1', 'scrape', 'tree', 'land', 'post', 'clod0', 'clod1', 'clod2', 'start', 'lever0', 'lever1', 'lever2', 'lever3', 'hand0', 'hand1', 'bell', 'dog0', 'dog1'];
/** How far the engine's note sits below the rev counter. The recorded engine idles lower and stops revving sooner than this car's, so its whole range is laid over ours; every interval (a gear change, a blip) stays exactly right. */
const PITCH = .85, ENGINE_LEVEL = .34;
/** The engine, in the audio thread. The table holds real engine cycles (two turns of the crank each), all the same length and all starting at the same point of the firing stroke.
 * It plays consecutive recorded cycles at whatever speed the revs ask, and when the revs have moved on, or after a few cycles, it fades over one cycle into another cycle recorded at the new revs:
 * of a handful picked at random, the one most like what is playing. Pulling and coasting are separate recordings, mixed by the throttle. */
const WORKLET = `
class Layer {
  constructor(T, N, m) { this.T = T; this.N = N; this.at = m.at; const n = this.n = m.n; this.rpm = Float32Array.from(m.rpm); this.next = Uint8Array.from(m.next, c => c === '1' ? 1 : 0); this.run = new Int32Array(n); for (let i = 1; i < n; i++) this.run[i] = this.run[i - 1] + (this.next[i - 1] ? 0 : 1);
    this.order = Int32Array.from(Array.from({ length: n }, (_, i) => i).sort((a, b) => this.rpm[a] - this.rpm[b])); this.sorted = Float32Array.from(this.order, i => this.rpm[i]); this.lo = this.sorted[2]; this.hi = this.sorted[n - 3];
    this.norm = new Float32Array(n); for (let i = 0; i < n; i++) { let s = 0; const b = 1 + (this.at + i) * N; for (let k = 0; k < N; k += 2) s += T[b + k] * T[b + k]; this.norm[i] = Math.sqrt(s) + 1e-9; }
    let f = 0; while (!this.next[this.order[f]]) f++; this.first = this.c = this.j = this.order[f]; this.left = 3; this.recent = new Int32Array(8).fill(-99); this.ri = 0; this.cand = new Int32Array(96); }
  pick(t) { const { sorted, order, rpm, next, T, N, c } = this, n = this.n; let a = 0, b = n; while (a < b) { const m = (a + b) >> 1; if (sorted[m] < t) a = m + 1; else b = m; } const k = a; let m = 0;
    for (let i = Math.max(0, k - 44); i < Math.min(n, k + 44); i++) { const q = order[i]; if (next[q] && q !== c && q !== c + 1 && Math.abs(Math.log(rpm[q] / t)) < .035) this.cand[m++] = q; }
    if (!m) for (let i = Math.max(0, k - 7); i < Math.min(n, k + 7); i++) { const q = order[i]; if (next[q] && q !== c && q !== c + 1) this.cand[m++] = q; }
    if (!m) { for (let i = 0; i < 2 * n; i++) { const q = order[Math.min(n - 1, Math.max(0, k + (i & 1 ? -(i >> 1) - 1 : i >> 1)))]; if (next[q] && q !== c) return q; } return this.first; } /* whatever is returned must have a cycle after it */
    const A = 1 + (this.at + c) * N, moving = Math.log(t / rpm[c]); let best = -9, bq = this.cand[0];
    for (let s = 0; s < Math.min(8, m); s++) { const r = s + Math.floor(Math.random() * (m - s)), q = this.cand[r]; this.cand[r] = this.cand[s]; const B = 1 + (this.at + q) * N; let d = 0; for (let i = 0; i < N; i += 2) d += T[A + i] * T[B + i];
      let sc = d / (this.norm[c] * this.norm[q]) - 2.5 * Math.abs(Math.log(rpm[q] / t)); if (Math.abs(moving) > .012 && this.run[q] === this.run[c] && (rpm[q] - rpm[c]) * moving > 0) sc += .2; for (let i = 0; i < 8; i++) if (Math.abs(q - this.recent[i]) < 3) { sc -= .3; break; }
      if (sc > best) { best = sc; bq = q; } }
    return bq; }
  wrap(target) { const t = Math.min(Math.max(target, this.lo), this.hi); this.c = this.j >= 0 ? this.j + 1 : this.c + 1; this.j = -1; this.left--; if (!this.next[this.c] || this.left <= 0 || Math.abs(Math.log(this.rpm[this.c] / t)) > .03) { this.j = this.pick(t); this.left = 2 + Math.floor(Math.random() * 4); this.recent[this.ri++ & 7] = this.j; } }
  at4(row, x) { const T = this.T, i = Math.floor(x), f = x - i, b = 1 + (this.at + row) * this.N + i, y0 = T[b - 1], y1 = T[b], y2 = T[b + 1], y3 = T[b + 2]; return y1 + .5 * f * (y2 - y0 + f * (2 * y0 - 5 * y1 + 4 * y2 - y3 + f * (3 * (y1 - y2) + y3 - y0))); }
  read(ph) { const x = ph * this.N, a = this.at4(this.c, x); return this.j < 0 ? a : a + ph * (this.at4(this.j, x) - a); }
}
class Engine extends AudioWorkletProcessor {
  static get parameterDescriptors() { return [{ name: 'rpm', defaultValue: 900, minValue: 100, maxValue: 12000, automationRate: 'k-rate' }, { name: 'load', defaultValue: 0, minValue: 0, maxValue: 1, automationRate: 'k-rate' }]; }
  constructor() { super(); this.ph = 0; this.r = 900; this.l = 0; this.port.onmessage = e => { const { table, meta, pitch } = e.data, T = new Float32Array(table.length + 4); T.set(table, 1); this.K = pitch; this.P = new Layer(T, meta.n, meta.pull); this.C = new Layer(T, meta.n, meta.coast); }; }
  process(_, outputs, p) { const o = outputs[0][0]; if (!this.P) return true; const rpm = p.rpm[0], load = p.load[0], a = 1 - Math.exp(-1 / (.012 * sampleRate)), b = 1 - Math.exp(-1 / (.03 * sampleRate)), k = this.K / (120 * sampleRate), P = this.P, C = this.C;
    for (let s = 0; s < o.length; s++) { this.r += (rpm - this.r) * a; this.l += (load - this.l) * b; this.ph += this.r * k; if (this.ph >= 1) { this.ph -= 1; const t = this.r * this.K; P.wrap(t); C.wrap(t); } const gp = Math.sqrt(this.l), gc = Math.sqrt(1 - this.l); o[s] = (gp > .003 ? gp * P.read(this.ph) : 0) + (gc > .003 ? gc * C.read(this.ph) : 0); }
    return true; }
}
registerProcessor('engine', Engine);`;
type Voice = { s: AudioBufferSourceNode; g: GainNode; p?: StereoPannerNode };
export class Sound {
  /** 0 while the engine is off, 1 when it runs. */ running = 1; /** How deep in a tall crop the car is, 0 to 1. */ field = 0; /** The weather: how strong the wind is (1 a breeze, 3 a gale), where the present gust stands (about 0.4 to 1.8), and how hard it rains. */ wind = 1; gust = 1; rain = 0; ready = false; volume = clamp(Number(localStorage.getItem('tr.vol') ?? .7), 0, 1); muted = localStorage.getItem('tr.mute') === '1';
  private c: AudioContext | null = null; private buf = new Map<string, AudioBuffer>(); private len: Record<string, number> = {}; private n: Record<string, Voice> = {}; private aim = new Map<AudioParam, number>(); private level = [1, 1]; private load = 0;
  private master!: GainNode; private cabin!: BiquadFilterNode; private eng!: GainNode; private out!: GainNode; private sky!: GainNode; private tyre!: GainNode; private side!: GainNode[]; private echo!: GainNode; private engEcho!: GainNode; private far!: GainNode;
  private table: Float32Array | null = null; private meta: unknown = null; private motor: AudioWorkletNode | null = null; private rival: { node: AudioWorkletNode; g: GainNode; f: BiquadFilterNode; p: StereoPannerNode; rpm: number } | null = null; private module: Promise<void> | null = null;
  private where: Place | null = null; private grid = new Map<number, { x: number; z: number; r: number }[]>(); private gear = 1; private handed = false; private clock = 0; private toll = 25 + Math.random() * 40; private strokes = 0; private bark = 6; private leaf = [0, 0]; private scan = 0; private open = 1; private inside = false; private ear: Ear = { x: 0, z: 0, fx: 0, fz: 1 };
  constructor() { void this.fetch(); document.addEventListener('visibilitychange', () => { if (this.c) void (document.hidden ? this.c.suspend() : this.c.resume()); }); }
  private async fetch() {
    try {
      const d = new OfflineAudioContext(2, 1, 48000), get = async (f: string) => { const r = await fetch(asset(`snd/${f}`)); if (!r.ok) throw new Error(f); return r; };
      this.len = await (await get('index.json')).json(); this.meta = await (await get('engine.json')).json();
      await Promise.all([get('engine.flac').then(async r => { this.table = (await d.decodeAudioData(await r.arrayBuffer())).getChannelData(0); }), ...[...LOOPS, ...SHOTS].map(async k => { this.buf.set(k, await d.decodeAudioData(await (await get(`${k}.mp3`)).arrayBuffer())); })]);
      this.ready = true; if (this.c) this.begin();
    } catch (e) { console.error('[sound] failed to load', e); }
  }
  /** The valley, so that trees, walls, farms and the church can be heard where they stand. */
  place(p: Place) { this.where = p; this.grid.clear(); for (const t of p.trees) { const k = Math.floor(t.x / 32) * 4096 + Math.floor(t.z / 32); let q = this.grid.get(k); if (!q) this.grid.set(k, q = []); q.push(t); } }
  /** The browser is holding the sound back until something is pressed. */ get blocked() { return !!this.c && this.c.state !== 'running'; }
  start() {
    if (this.c) { if (this.c.state === 'suspended' && !document.hidden) void this.c.resume(); return; }
    const c = this.c = new AudioContext({ latencyHint: 'interactive' }), l = c.createDynamicsCompressor(); l.threshold.value = -9; l.knee.value = 8; l.ratio.value = 4; l.attack.value = .006; l.release.value = .22; l.connect(c.destination);
    const gain = (v: number, to: AudioNode) => { const n = c.createGain(); n.gain.value = v; n.connect(to); return n; }, filter = (type: BiquadFilterType, f: number, to: AudioNode, q = .7) => { const n = c.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; n.connect(to); return n; };
    this.master = gain(this.muted ? 0 : this.volume, l); this.cabin = filter('lowpass', 18000, this.master, .5); this.eng = gain(0, this.cabin); this.out = gain(this.level[1], this.cabin); this.sky = gain(this.level[1], this.master); this.tyre = gain(1, this.out);
    // what comes back off things the car passes: its own noise, a few milliseconds late, on the side the thing is on. A row of trees goes whup, whup, whup; a wall is a steady brightening
    { const split = c.createGain(); this.side = [-1, 1].map((sd, i) => { const p = c.createStereoPanner(); p.pan.value = sd * .92; p.connect(this.cabin); const g = gain(0, p), dl = c.createDelay(.1); dl.delayTime.value = i ? .017 : .012; split.connect(dl); dl.connect(g); return g; }); this.far = gain(.6, filter('highpass', 450, filter('lowpass', 4200, split))); }
    // the valley answering: a quiet, dull copy of the loudest things, a third of a second late
    { const d = c.createDelay(1); d.delayTime.value = .36; const lp = filter('lowpass', 1300, gain(.5, this.master)); d.connect(lp); lp.connect(gain(.3, d)); this.echo = gain(1, d); this.engEcho = gain(0, this.echo); }
    this.module = (c.audioWorklet ? c.audioWorklet.addModule(URL.createObjectURL(new Blob([WORKLET], { type: 'text/javascript' }))) : Promise.reject(new Error('this page is not served securely, so the browser will not run the engine sound'))).catch(e => { console.error('[sound] engine', e); this.table = null; });
    if (this.ready) this.begin();
  }
  private engine() { const c = this.c!, n = new AudioWorkletNode(c, 'engine', { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1] }); n.port.postMessage({ table: this.table!.slice(), meta: this.meta, pitch: PITCH }); return n; }
  private begin() {
    void this.module!.then(() => { if (this.motor || !this.table) return; const m = this.motor = this.engine(); m.connect(this.eng); this.eng.connect(this.far); this.eng.connect(this.engEcho); });
    const c = this.c!, play = (k: string, to: AudioNode, pan?: number, name = k) => { const s = c.createBufferSource(), g = c.createGain(), L = this.len[k]; s.buffer = this.buf.get(k)!; s.loop = true; s.loopStart = L * .5; s.loopEnd = L * 1.5; g.gain.value = 0; let p: StereoPannerNode | undefined; if (pan !== undefined) { p = c.createStereoPanner(); p.pan.value = pan; s.connect(g).connect(p).connect(to); } else s.connect(g).connect(to); s.start(0, L * (.5 + Math.random() * .9)); this.n[name] = { s, g, p }; };
    for (const k of ['road', 'grass', 'slide', 'howl', 'wind']) play(k, this.tyre, k === 'slide' || k === 'howl' ? 0 : undefined); play('wheat', this.out); play('birds', this.sky); play('air', this.sky); play('trees', this.sky, -.8, 'treesL'); play('trees', this.sky, .8, 'treesR'); play('hens', this.sky, 0); this.tyre.connect(this.far);
  }
  private to(p: AudioParam, v: number, t: number) { const a = this.aim.get(p); if (a !== undefined && Math.abs(a - v) < Math.max(.002, Math.abs(a) * .004)) return; this.aim.set(p, v); p.setTargetAtTime(v, this.c!.currentTime, t); }
  /** Separate levels for the engine and for everything else. */
  mix(engine: number, world: number) { this.level = [engine, world]; if (!this.c) return; const t = this.c.currentTime; this.out.gain.setTargetAtTime(world, t, .04); this.sky.gain.setTargetAtTime(world * (this.inside ? .3 : 1), t, .04); }
  /** What you hear while paused: the engine ticking over and the birds, so volume changes can be judged. */
  idle(dt: number) { this.frame(dt, { rpm: 900, speed: 0, shift: 0, throttle: 0, hit: 0, limit: 0, gear: this.gear, wheels: [], p: [this.ear.x, 0, this.ear.z], R: [1, 0, 0, 0, 1, 0, 0, 0, 1] } as unknown as Car, this.inside); }
  /** Silence without throwing anything away; start() picks up again. */
  pause() { if (this.c?.state === 'running') void this.c.suspend(); }
  /** A single sound, placed left or right. Loud ones come back off the hills. */
  shot(k: string, vol: number, rate = 1, pan = 0, tone = 0) { const c = this.c, b = this.buf.get(k); if (!c || !b || c.state !== 'running') return; const s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); s.buffer = b; s.playbackRate.value = rate * (.94 + Math.random() * .12); g.gain.value = vol; p.pan.value = clamp(pan, -1, 1); let last: AudioNode = s.connect(g); if (tone) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = tone; f.Q.value = .5; last = last.connect(f); } last.connect(p).connect(tone ? this.sky : this.out); if (!tone && /^(pop|crash|wall|tree|land)/.test(k)) { const e = c.createGain(); e.gain.value = k[0] === 'p' ? .3 : .16; g.connect(e).connect(this.echo); s.onended = () => { p.disconnect(); e.disconnect(); }; } else s.onended = () => p.disconnect(); s.start(); }
  /** A sound out in the valley: quieter and duller the further off it is, and on the side it comes from. */
  private afar(k: string, x: number, z: number, vol: number, reach: number, rate = 1) { const e = this.ear, dx = x - e.x, dz = z - e.z, d = Math.hypot(dx, dz) + .001, g = vol / (1 + d / reach); if (g < .004) return; this.shot(k, g * (this.inside ? .45 : 1), rate, -(dx * e.fz - dz * e.fx) / d * Math.min(1, d / 12), Math.max(900, 11000 / (1 + d / (reach * 2.2)))); }
  set(v: number, m = false) { this.volume = clamp(Math.round(v * 10) / 10, 0, 1); this.muted = m; localStorage.setItem('tr.vol', String(this.volume)); localStorage.setItem('tr.mute', m ? '1' : '0'); if (this.c) this.master.gain.setTargetAtTime(m ? 0 : this.volume, this.c.currentTime, .05); return m ? 'Sound off' : `Volume ${Math.round(this.volume * 100)}%`; }
  /** Once a picture: everything follows the car, and the listener is wherever the camera is. */
  frame(dt: number, car: Car, inside: boolean, ear?: Ear, hand = false, other?: Other | null) {
    const c = this.c; if (!c || !this.n.road) return; if (ear) this.ear = ear; const e = this.ear, v = car.speed, T = (k: string) => this.n[k].g.gain; this.inside = inside; this.clock += dt;
    // ---- engine: revs and how far the throttle is open, nothing else
    const on = car.shift > .06 ? .1 : car.throttle; this.load += (on - this.load) * (1 - Math.exp(-dt * (on > this.load ? 16 : 9))); const L = this.load;
    if (this.motor) { const m = this.motor.parameters; this.to(m.get('rpm')!, clamp(car.rpm, 500, 9000), .008); this.to(m.get('load')!, clamp(L * L * .35 + L * .65, 0, 1), .012); }
    this.to(this.eng.gain, this.level[0] * this.running * ENGINE_LEVEL * (inside ? .85 : 1), .1); this.to(this.cabin.frequency, inside ? 2100 : 17000, .1); this.to(this.engEcho.gain, inside ? .015 : .03 + .12 * L * smooth(2500, 6500, car.rpm), .08); this.to(this.sky.gain, this.level[1] * (inside ? .3 : 1), .15);
    // ---- tyres and ground
    let gr = 0, sl = 0, side = 0, lock = 0; for (const w of car.wheels) { gr += w.grass / 4; const s = w.slide * (1 - w.grass) * Math.min(1, w.load / 2500); if (s > sl) { sl = s; side = w.x > 0 ? -1 : 1; } if (Math.abs(w.omega) < 3 && v > 4 && w.load > 500) lock = Math.max(lock, (1 - w.grass) * smooth(4, 12, v)); }
    const s = Math.min(1, v / 45), scrub = smooth(.58, 1.05, car.limit) * smooth(5, 14, v) * (1 - gr); /* the fronts start to sing before they let go: that is your warning */
    this.to(T('road'), Math.pow(s, .8) * .5 * (1 - gr * .75), .1); this.to(this.n.road.s.playbackRate, .72 + Math.min(.7, v * .011), .15); this.to(T('grass'), gr * Math.min(1, v / 14) * .9 * (1 - this.field * .6), .05); this.to(this.n.grass.s.playbackRate, .8 + Math.min(.5, v * .012), .15);
    this.to(T('slide'), Math.max(scrub * .14, sl * .4) * (1 - lock * .5), .06); this.to(this.n.slide.s.playbackRate, lerp(.74, 1, Math.min(1, sl * 1.4)) + Math.min(.1, v * .0025), .09); this.to(this.n.slide.p!.pan, side * .35 * Math.min(1, sl * 2), .1); this.to(T('howl'), lock * (hand ? .4 : .3), .05); this.to(this.n.howl.s.playbackRate, .8 + Math.min(.3, v * .008), .1);
    this.to(T('wind'), s * s * .62 + (car.nitro || 0) * .55, .10); this.to(this.n.wind.s.playbackRate, 1 + (car.nitro || 0) * .45, .12); this.to(T('wheat'), this.field * smooth(1.5, 16, v) * .95, .07); this.to(this.n.wheat.s.playbackRate, .82 + Math.min(.4, v * .010), .1);
    // ---- the gear lever and the handbrake, heard as they are worked
    if (car.gear !== this.gear) { this.gear = car.gear; if (this.clock > 1) this.shot('lever' + Math.floor(Math.random() * 4), inside ? .5 : .22, 1, .1); } if (hand !== this.handed) { this.handed = hand; this.shot(hand ? 'hand0' : 'hand1', inside ? .3 : .12, 1, .15); }
    // ---- what stands beside the road throws the car's own noise back
    const P = this.where, R = car.R, back = [0, 0], line = [0, 0];
    if (P && v > 3) for (const q of P.solids.near(car.p[0], car.p[2])) { if (q.gone) continue; const dx = q.x - car.p[0], dz = q.z - car.p[2], lat = dx * R[0] + dz * R[2], along = dx * R[6] + dz * R[8], reach = q.hw ? Math.hypot(q.hw, q.hd!) : q.r, d = Math.max(.6, Math.abs(lat) - reach * .7); if (Math.abs(along) > 4.5 + reach || d > 8) continue; /* 8 m is as far as near() is sure to have looked */ const w = smooth(8, 1.2, d) * Math.cos(Math.min(1, Math.abs(along) / (4.5 + reach)) * Math.PI / 2) ** 2, i = lat > 0 ? 0 : 1; /* a wall or hedge runs on and on, so it is a steady presence; single things come and go */ if (q.kind === 'wall' || q.kind === 'hedge') line[i] += w * (q.kind === 'wall' ? .3 : .16); else back[i] += w * (q.kind === 'house' ? 1 : q.kind === 'tree' ? .85 : .3); }
    const push = smooth(6, 40, v) * (inside ? .35 : 1); for (let i = 0; i < 2; i++) this.to(this.side[i].gain, (Math.min(1, back[i]) + Math.min(.4, line[i])) * push * .85, .018);
    // ---- the air: wind in whatever trees are near, wind over open ground where there are none, birds while you are slow enough to hear them
    if (P && (this.scan -= dt) < 0) { this.scan = .1; let l = 0, r = 0; const ci = Math.floor(e.x / 32), cj = Math.floor(e.z / 32); for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) for (const t of this.grid.get((ci + a) * 4096 + cj + b) ?? []) { const dx = t.x - e.x, dz = t.z - e.z, d = Math.hypot(dx, dz) + .01, w = t.r * .12 / (1 + (d / 11) ** 2), sd = (dx * e.fz - dz * e.fx) / d * Math.min(1, d / 5); l += w * (.5 + .5 * sd); r += w * (.5 - .5 * sd); } this.leaf = [Math.min(1, l), Math.min(1, r)]; this.open = 1 - Math.min(1, (l + r) * .7); }
    const gust = Math.min(2.4, (.45 + .55 * this.gust) * this.wind ** .8 * (.9 + .1 * Math.sin(this.clock * .83 + 1))), hush = lerp(1, .25, smooth(6, 30, v)); this.to(T('treesL'), Math.sqrt(this.leaf[0]) * gust * .8 * hush, .25); this.to(T('treesR'), Math.sqrt(this.leaf[1]) * gust * .8 * hush, .25); this.to(T('air'), (this.open * .55 + (this.wind - 1) * .25) * gust * Math.max(hush, Math.min(1, (this.wind - 1) * .4)), .5); this.to(T('birds'), lerp(1, .16, smooth(4, 24, v)), .6);
    // ---- the farms and the church
    if (P) { let best = 1e9, f = P.farms[0]; for (const q of P.farms) { const d = Math.hypot(q.x - e.x, q.z - e.z); if (d < best) { best = d; f = q; } } const near = f ? smooth(75, 14, best) : 0; this.to(T('hens'), near * .5 * hush, .4); if (f) this.to(this.n.hens.p!.pan, clamp(-((f.x - e.x) * e.fz - (f.z - e.z) * e.fx) / (best + 1), -1, 1) * .8, .2);
      if ((this.bark -= dt) < 0) { this.bark = 7 + Math.random() * 16; if (f && best < 170 && Math.random() < .6) this.afar('dog' + (Math.random() < .5 ? 0 : 1), f.x + 9, f.z - 6, .7, 40, .9 + Math.random() * .2); }
      if ((this.toll -= dt) < 0) { if (this.strokes <= 0) this.strokes = 1 + Math.floor(Math.random() * 4); this.afar('bell', P.church.x, P.church.z, .6, 230); this.toll = --this.strokes > 0 ? 2.2 : 70 + Math.random() * 110; } }
    // ---- the other car
    if (other && this.table && this.motor) { if (!this.rival) { const node = this.engine(), g = c.createGain(), f = c.createBiquadFilter(), p = c.createStereoPanner(); g.gain.value = 0; f.type = 'lowpass'; node.connect(f).connect(g).connect(p).connect(this.cabin); this.rival = { node, g, f, p, rpm: other.rpm }; }
      const r = this.rival, dx = other.x - e.x, dz = other.z - e.z, d = Math.hypot(dx, dz) + .01, closing = -((other.vx - car.v[0]) * dx + (other.vz - car.v[2]) * dz) / d, rising = (other.rpm - r.rpm) / Math.max(dt, .001); r.rpm = other.rpm; this.to(r.node.parameters.get('rpm')!, clamp(other.rpm * (1 + clamp(closing, -80, 80) / 343), 500, 9500), .02); this.to(r.node.parameters.get('load')!, clamp(.35 + rising / 2500, .05, 1), .08); this.to(r.g.gain, this.level[0] * ENGINE_LEVEL * 1.3 * (inside ? .5 : 1) / (1 + d / 7), .06); this.to(r.f.frequency, 15000 / (1 + d / 60), .1); this.to(r.p.pan, clamp(-(dx * e.fz - dz * e.fx) / d * Math.min(1, d / 4), -1, 1) * .9, .05);
    } else if (this.rival) this.to(this.rival.g.gain, 0, .2);
  }
}
