/** Where you come back to: the coast as you left it, your car standing in the road with its lamps on, and four things you can do. */
import * as m from '../engine/math'; import type { View } from './camera'; import type { Car } from './car'; import { Film, plus, slow, type Ground, type Shot } from './film'; import type { Track } from './track';
// One slow move, there and back in a minute and a half: low behind the car, close to the wet road.
const SHOTS: Shot[] = [{ long: 1e9, see: q => { const u = .5 - .5 * Math.cos(q.s * Math.PI * 2 / 90); return { eye: plus(q.with(-6.4 + 1.6 * u, 3.6 - 1.1 * u, .62 + .25 * u), q.hand(.008)), at: q.car(-1.1 + .5 * u, .78, 5.5), mm: 34, stop: 1.5, on: 6 }; } }];
export interface Kept { v: 1; at: number; /** The story's clock, see storyDay. */ hours: number; found: boolean }
const KEY = 'tr.story';
export const kept = (): Kept | null => { try { const q = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Kept | null; return q?.v === 1 && Number.isFinite(q.at) && Number.isFinite(q.hours) ? q : null; } catch { return null; } };
export const keep = (q: Kept | null) => { try { if (q) localStorage.setItem(KEY, JSON.stringify(q)); else localStorage.removeItem(KEY); } catch { /* private window: it lasts until the page is closed */ } };
export class Front extends Film {
  private menu = document.createElement('div'); private items: HTMLButtonElement[]; private on = 0;
  constructor(car: Car, track: Track, land: Ground, body: ArrayLike<number>, head: number[], choices: [string, () => void][]) {
    super(car, track, land, body, head); this.t = 0; document.body.classList.remove('filming'); const h = document.createElement('h1'), nav = document.createElement('nav'); this.menu.id = 'front'; h.textContent = 'Tramontane';
    this.items = choices.map(([text, f], i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = text; b.onclick = f; b.onpointerenter = () => this.to(i); b.onfocus = () => this.to(i, false); return b; }); nav.append(...this.items); this.menu.append(h, nav); document.body.append(this.menu); this.to(0, false);
  }
  private to(i: number, focus = true) { this.on = (i + this.items.length) % this.items.length; this.items.forEach((b, j) => b.classList.toggle('on', j === this.on)); if (focus) this.items[this.on].focus({ preventScroll: true }); }
  /** A key while it is showing. True when the key was meant for the list. */
  key(e: KeyboardEvent) { const up = ['ArrowUp', 'KeyW'].includes(e.code), down = ['ArrowDown', 'KeyS', 'Tab'].includes(e.code); if (up || down) { e.preventDefault(); this.to(this.on + (up || (e.code === 'Tab' && e.shiftKey) ? -1 : 1)); } else if (['Enter', 'Space', 'NumpadEnter'].includes(e.code)) { e.preventDefault(); if (!e.repeat) this.items[this.on].click(); } return true; }
  press(k: string) { if (k === 'up') this.to(this.on - 1); else if (k === 'down') this.to(this.on + 1); else if (k === 'a') this.items[this.on].click(); return true; }
  gone() { this.menu.classList.add('gone'); this.menu.inert = true; setTimeout(() => this.menu.remove(), 1600); }
  /** `since`: seconds since you chose to drive on, or below zero while it waits. The camera then settles behind the car while the engine catches. */
  frame(dt: number, cam: View, since: number) { if (this.done) return; this.t += dt; const k = since < 0 ? 0 : slow(m.clamp(since / 2.8, 0, 1)); this.shoot(SHOTS, 0, this.t, dt, cam, k); if (k >= 1) this.leave(); }
}
