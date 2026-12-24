/** Two people in one car, each at their own computer. Both computers run the whole game: the same road, the same film, the same night, all by one clock. What is said between them is small:
 * whoever is at the wheel tells the other thirty times a second what their hands do and where the car is, and the other computer drives its own copy of the car with that, gently held to the truth.
 * So every bump, mark and dent happens on both sides by itself, and nothing ever stutters because a message was late.
 * One of the two leads: their computer decides when a scene begins. If they leave, the other one has the whole story already, and goes on. */
import { clamp } from '../engine/math'; import { relay } from './crowd'; import type { Car, Drive } from './car'; import type { Parts } from './parts';
const WRAP = 600000 /* ms: short enough that a small number still holds it to a tenth of a millisecond */, BEAT = 1000 / 30, STATE = 40, LOOK = 6, BLOW = 9, VERSION = 4, RAD = 60 / (2 * Math.PI);
const Kind = { State: 1, Look: 2, Blows: 3, Piece: 4 } as const, PIECE = 236, Flag = { Hand: 1, Boost: 2, Analog: 4, Back: 8, Taken: 16 } as const;
/** Where the story is: enough to start it, or to walk in on it. */
export interface Where { at: number; hours: number; found: boolean; /** Whether it begins with the opening film. */ film: boolean; paint: string; /** The scene after the first night, and where the two of you have stopped for good: sample, side, clothes, one after the other. */ sc?: number; stood?: number[]; /** How far into that scene (Mark in story.ts). */ mk?: number[] }
/** What somebody who arrives in the middle needs to know besides: which scene is on, and since when. */
export interface Midway extends Where { scene: '' | 'opening' | 'wreck'; since: number }
const LETTERS = 'abcdefghjkmnpqrstuvwxyz23456789'; export const newCode = () => [...crypto.getRandomValues(new Uint8Array(6))].map(b => LETTERS[b % LETTERS.length]).join('');
/** The code in what somebody typed or pasted: the code itself, or the whole link. */
export const codeIn = (s: string) => /with=([a-z0-9]{5,16})/i.exec(s)?.[1].toLowerCase() ?? /^\s*([a-z0-9]{5,16})\s*$/i.exec(s)?.[1].toLowerCase() ?? '';
/** The relay lets nothing longer than 300 characters through. Whoever has been stopped often leaves out the oldest of those who stand there. */
export const fitted = <T extends { w: Where }>(q: T): T => { let w = q.w; while (JSON.stringify({ ...q, w }).length > 300 && w.stood?.length) w = { ...w, stood: w.stood.slice(3) }; return { ...q, w }; };
export class Duo {
  /** Empty while nobody was asked along. */ code = ''; /** The friend's computer is connected. */ here = false; /** They have loaded the game and pressed something. */ ready = false; /** This computer decides when things begin. */ lead = true; /** This player is at the wheel. */ drives = true; /** How far their game has loaded, 0 to 1. */ loaded = 0; /** Something to tell the player about the connection. */ trouble = '';
  /** Where the friend looks, in the car: round to the left and down, or null when their camera is not in their head. */ gaze: [number, number] | null = null; /** The story's hour, as the driver's computer has it. */ hours = 0; /** The driver has taken the wheel after the opening film. */ taken = false; /** The driver is taking time back. */ rewinding = false;
  /** Anything above changed. */ onChange: () => void = () => {}; /** Both begin, at this moment of the shared clock. */ onBegin: (w: Where, at: number) => void = () => {}; /** You arrive in the middle of it. */ onSync: (w: Midway) => void = () => {}; /** They arrived, or came back, while you are playing. Send them everything. */ onArrive: () => void = () => {}; onLeft: () => void = () => {}; /** Any other message of the story. */ onTold: (q: { t: string; [k: string]: unknown }) => void = () => {};
  /** You have pressed something, so that sound is allowed. */ awake = false; /** You are in the middle of the story. */ running = false; /** Seconds played. */ played = 0; /** The colour of your car. */ paint = () => 'petrol';
  private ws: WebSocket | null = null; private off = 0; private best = 1e9; private tries = 0; private s: Float32Array | null = null; private heard = 0; private sent = 0; private looked = 0; private seat = 0; private blows: number[] = []; private feed = false; private hit: Parts['hit'] | null = null; private press: Parts['press'] | null = null; private mine = 0; private met = false;
  get on() { return this.code !== ''; } /** The other one is driving, and this computer follows. */ get follows() { return this.here && this.ready && !this.drives; } /** Things are decided here. */ get leads() { return !this.here || this.lead; }
  /** Milliseconds, the same on both computers. */ now() { return performance.now() + this.off; }
  get link() { return `${/^(localhost|127)/.test(location.hostname) && location.port === '4178' ? 'https://tramontane.werz.xyz' : location.origin}/play?with=${this.code}`; }
  /** Opens the car door: a new room, or one you came from before. */ invite(code = newCode()) { if (this.code === code) return; this.lead = true; this.drives = true; this.enter(code); }
  join(code: string) { this.lead = false; this.drives = false; this.enter(code); }
  private enter(code: string) { this.shut(); this.code = code; this.trouble = ''; this.tries = 0; this.met = false; const u = new URL(location.href); u.searchParams.set('with', code); history.replaceState(null, '', u); this.open(); this.onChange(); }
  leave(why = '') { this.shut(); this.code = ''; this.here = this.ready = false; this.lead = this.drives = true; this.trouble = why; this.gaze = null; const u = new URL(location.href); u.searchParams.delete('with'); history.replaceState(null, '', u); this.onChange(); }
  private shut() { const w = this.ws; this.ws = null; w?.close(); this.s = null; }
  private open() {
    const w = this.ws = new WebSocket(`${relay()}/race/${this.code}`); w.binaryType = 'arraybuffer';
    w.onopen = () => { this.tries = 0; this.best = 1e9; this.trouble = ''; for (let i = 0; i < 8; i++) setTimeout(() => { if (w === this.ws) this.tell({ t: 'ping', c: performance.now() }); }, i * 160); this.hello(); this.onChange(); };
    w.onmessage = e => { if (w !== this.ws) return; if (typeof e.data !== 'string') { this.take(new Float32Array(e.data)); return; } let q: { t: string; [k: string]: unknown }; try { q = JSON.parse(e.data); } catch { return; } this.hear(q); };
    w.onclose = () => { if (w !== this.ws || !this.on) return; const had = this.here; this.here = this.ready = false; if (++this.tries > 40) { this.leave('The connection to your friend is gone. Check yours, then ask them along again.'); if (had) this.onLeft(); return; } this.trouble = 'The connection was lost. Trying again.'; if (had) this.gone(); this.onChange(); setTimeout(() => { if (w === this.ws && this.on) this.open(); }, Math.min(5000, 500 * this.tries)); };
  }
  tell(o: object) { if (this.ws?.readyState === 1) this.ws.send(JSON.stringify(o)); }
  private hello() { this.tell({ t: 'hi', v: VERSION, ready: this.awake, lead: this.lead, drives: this.drives, run: this.running ? Math.round(this.played) : -1, load: +this.mine.toFixed(2) }); }
  /** You have pressed something. */ wake() { if (this.awake) return; this.awake = true; this.hello(); }
  progress(k: number) { if (k >= 1 || k > this.mine + .08) { this.mine = k; this.hello(); } }
  /** Both of you change places. */ swap() { this.drives = !this.drives; this.s = null; this.tell({ t: 'seats', drives: this.drives }); this.onChange(); }
  private gone() { this.gaze = null; this.lead = true; this.drives = true; this.onLeft(); }
  private hear(q: { t: string; [k: string]: unknown }) {
    if (q.t === 'pong') { const t = performance.now(), rtt = t - Number(q.c); if (rtt < this.best) { this.best = rtt; this.off = Number(q.now) + rtt / 2 - t; } }
    else if (q.t === 'seat') { this.seat = Number(q.seat); this.here = !!q.friend; this.onChange(); }
    else if (q.t === 'join') { this.here = true; this.ready = false; this.loaded = 0; this.hello(); this.onChange(); }
    else if (q.t === 'full') this.leave('There are already two people in that car.');
    else if (q.t === 'left') { const had = this.ready; this.here = this.ready = false; this.loaded = 0; if (had && this.running) this.gone(); this.onChange(); }
    else if (q.t === 'hi') {
      if (q.v !== VERSION) { this.leave('Your friend has another version of the game. Both of you, reload the page.'); return; } this.here = true; this.loaded = Number(q.load) || 0;
      /* two who both think they lead, or both follow: whoever has played further decides, or else who was here first */ const theirs = Number(q.run), ours = this.running ? Math.round(this.played) : -1; if (!!q.lead === this.lead) { this.lead = ours !== theirs ? ours > theirs : this.seat === 0; } if (!!q.drives === this.drives) this.drives = this.lead;
      const was = this.ready; this.ready = !!q.ready; if (!this.met) { this.met = true; this.hello(); } if (this.ready && !was && this.running && this.lead) this.onArrive(); this.onChange(); }
    else if (q.t === 'seats') { this.drives = !q.drives; this.s = null; this.onChange(); }
    else if (q.t === 'begin') this.onBegin(q.w as Where, Number(q.at)); else if (q.t === 'sync') this.onSync(q.w as Midway); else this.onTold(q);
  }
  /** The one who leads says when. */ begin(w: Where, wait = 1700) { const at = this.now() + wait; const q = fitted({ t: 'begin', w, at }); this.tell(q); this.onBegin(q.w, at); } sync(w: Midway) { this.tell(fitted({ t: 'sync', w })); }
  // ---- the car
  /** What a crash does to the metal is worked out once, by whoever drives, and told to the other: two computers would never bend it alike. */
  mind(parts: Parts) {
    const hit = this.hit = parts.hit.bind(parts), press = this.press = parts.press.bind(parts), note = (k: number, a: number[], u: number[], x: number, y: number, f: number) => { if (this.here && this.ready && this.blows.length < 400) this.blows.push(k === 0 ? 0 : f, ...a, ...u, x, y); };
    parts.hit = (a, u, dv, half) => { if (this.follows && !this.feed) return 0; note(0, a, u, dv, half, 0); return hit(a, u, dv, half); }; parts.press = (a, u, C, half, force) => { if (this.follows && !this.feed) return; note(1, a, u, C, half, Math.max(1, force)); press(a, u, C, half, force); };
  }
  /** Something larger, cut into pieces small enough for the relay: the state of a battered car, for a friend who gets in later. */
  async give(o: object) { const z = new Uint8Array(await new Response(new Blob([JSON.stringify(o)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()), n = Math.ceil(z.length / PIECE); for (let i = 0; i < n; i++) { const a = new Float32Array(4 + PIECE / 4); a.set([Kind.Piece, i, n, z.length]); new Uint8Array(a.buffer, 16).set(z.subarray(i * PIECE, (i + 1) * PIECE)); if (this.ws?.readyState !== 1) return; this.ws.send(a.buffer); } }
  private pile: Uint8Array | null = null; private got = 0; /** Something larger has arrived. */ onGiven: (o: unknown) => void = () => {};
  private piece(a: Float32Array) { const [, i, n, size] = a; if (i === 0) { this.pile = new Uint8Array(Math.min(size, 1e6)); this.got = 0; } if (!this.pile || i !== this.got) { this.pile = null; return; } this.pile.set(new Uint8Array(a.buffer, 16).subarray(0, Math.min(PIECE, this.pile.length - i * PIECE)), i * PIECE); if (++this.got < n) return; const z = this.pile; this.pile = null; void new Response(new Blob([z as Uint8Array<ArrayBuffer>]).stream().pipeThrough(new DecompressionStream('gzip'))).json().then(o => this.onGiven(o)).catch(e => console.error('[duo]', e)); }
  private take(a: Float32Array) {
    if (a[0] === Kind.Piece && a.length === 4 + PIECE / 4) { this.piece(a); return; } const now = performance.now(); if (a[0] === Kind.State && a.length === STATE) { if (this.drives) return; this.s = a; this.heard = now; const f = a[34]; this.hours = a[35]; this.taken = !!(f & Flag.Taken); this.rewinding = !!(f & Flag.Back); this.gaze = a[38] === 3 ? [a[36], a[37]] : null; }
    else if (a[0] === Kind.Look && a.length === LOOK) { if (this.drives) this.gaze = a[3] === 3 ? [a[1], a[2]] : null; }
    else if (a[0] === Kind.Blows) { this.feed = true; for (let i = 1; i + BLOW <= a.length; i += BLOW) { const f = a[i], at = [...a.subarray(i + 1, i + 4)], u = [...a.subarray(i + 4, i + 7)]; if (f === 0) this.hit?.(at, u, a[i + 7], a[i + 8]); else this.press?.(at, u, a[i + 7], a[i + 8], f); } this.feed = false; } }
  /** What the driver's hands do. */ get hands(): Drive { const s = this.s; if (!s || performance.now() - this.heard > 1200) return { throttle: 0, brake: 0, steer: this.s?.[33] ?? 0, hand: false, analog: true }; const f = s[34]; return { throttle: s[31], brake: s[32], steer: s[33], hand: !!(f & Flag.Hand), boost: !!(f & Flag.Boost), analog: !!(f & Flag.Analog) }; }
  /** Nothing was heard for a while: seconds. */ get silent() { return this.follows && this.s ? (performance.now() - this.heard) / 1000 : 0; }
  /** After our copy of the car has moved: takes it back towards where it really is. */
  hold(c: Car, dt: number) {
    const s = this.s; if (!s || !this.follows || performance.now() - this.heard > 700) return; /* old news would drag the car back */ let d = this.now() % WRAP - s[1]; if (d < -WRAP / 2) d += WRAP; if (d > WRAP / 2) d -= WRAP; const t = this.rewinding ? 0 : clamp(d / 1000, -.05, .4), to = [s[2] + s[9] * t, s[3] + s[10] * t, s[4] + s[11] * t], far = Math.hypot(to[0] - c.p[0], to[1] - c.p[1], to[2] - c.p[2]), jump = far > 5, k = jump ? 1 : 1 - Math.exp(-(this.rewinding ? 20 : 7) * dt), kv = jump ? 1 : 1 - Math.exp(-14 * dt);
    const [x, y, z, w] = [s[5], s[6], s[7], s[8]], [a, b, e] = [s[12] * t / 2, s[13] * t / 2, s[14] * t / 2], q = [x + a * w + b * z - e * y, y + b * w + e * x - a * z, z + e * w + a * y - b * x, w - a * x - b * y - e * z], same = c.q[0] * q[0] + c.q[1] * q[1] + c.q[2] * q[2] + c.q[3] * q[3] < 0 ? -1 : 1;
    for (let i = 0; i < 3; i++) { c.p[i] += (to[i] - c.p[i]) * k; c.v[i] += (s[9 + i] - c.v[i]) * kv; c.w[i] += (s[12 + i] - c.w[i]) * kv; } let l = 0; for (let i = 0; i < 4; i++) { c.q[i] += (q[i] * same - c.q[i]) * k; l += c.q[i] ** 2; } l = Math.sqrt(l) || 1; for (let i = 0; i < 4; i++) c.q[i] /= l;
    c.steer += (s[15] - c.steer) * kv; c.cmd += (s[16] - c.cmd) * kv; c.gear = s[18]; c.rpm += (s[17] - c.rpm) * kv; c.motor(c.rpm / RAD); c.nitro = s[21]; c.fuel = s[22]; c.wheels.forEach((h, i) => { h.omega += (s[23 + i] - h.omega) * kv; if (this.rewinding || jump) h.comp = s[27 + i]; }); c.settle(); }
  /** Once a frame: tells the other one what they need. `look`: where your camera points, in the car. */
  frame(c: Car, d: Drive, hours: number, look: [number, number], view: number, taken: boolean, back: boolean) {
    if (!this.here || !this.ready || this.ws?.readyState !== 1) { this.blows.length = 0; return; } const now = performance.now();
    if (this.drives) {
      while (this.blows.length) { const b = this.blows.splice(0, BLOW * 6), a = new Float32Array(1 + b.length); a[0] = Kind.Blows; a.set(b, 1); this.ws.send(a.buffer); }
      if (now - this.sent < BEAT) return; this.sent = now; const s = new Float32Array(STATE); s[0] = Kind.State; s[1] = this.now() % WRAP; s.set(c.p, 2); s.set(c.q, 5); s.set(c.v, 9); s.set(c.w, 12); s[15] = c.steer; s[16] = c.cmd; s[17] = c.rpm; s[18] = c.gear; s[19] = c.throttle; s[20] = c.brake; s[21] = c.nitro; s[22] = c.fuel; c.wheels.forEach((w, i) => { s[23 + i] = w.omega; s[27 + i] = w.comp; });
      s[31] = d.throttle; s[32] = d.brake; s[33] = d.steer; s[34] = (d.hand ? Flag.Hand : 0) | (d.boost ? Flag.Boost : 0) | (d.analog ? Flag.Analog : 0) | (back ? Flag.Back : 0) | (taken ? Flag.Taken : 0); s[35] = hours; s[36] = look[0]; s[37] = look[1]; s[38] = view; this.ws.send(s.buffer);
    } else if (now - this.looked > 66) { this.looked = now; this.ws.send(new Float32Array([Kind.Look, look[0], look[1], view, 0, 0]).buffer); } }
}
