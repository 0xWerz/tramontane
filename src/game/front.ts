/** Where every evening begins: the coast road, your car standing in it with its lamps on, the name of the game. Then who is coming with you.
 * Tramontane is made for two people. The first choice is always the friend; playing alone is there, one line further down. */
import * as m from '../engine/math'; import type { View } from './camera'; import type { Car } from './car'; import { codeIn, type Duo } from './duo'; import { Film, plus, slow, type Ground, type Shot } from './film'; import { make, Pages, plan, type Page, type Row } from './pages'; import type { Stood } from './story'; import type { Track } from './track';
// One slow move, there and back in a minute and a half: low behind the car, close to the wet road. The car stands on the right; the left of the picture is dark, for the words.
const SHOTS: Shot[] = [{ long: 1e9, see: q => { const u = .5 - .5 * Math.cos(q.s * Math.PI * 2 / 90); return { eye: plus(q.car(2.9 - .8 * u, .60 + .22 * u, -7.0 + 1.3 * u), q.hand(.007)), at: q.car(1.85 - .35 * u, .86, 5.5), mm: 34, stop: 1.6, on: 6.6 - 1.1 * u }; } }];
/** What is written down between two evenings. */
export interface Kept { v: 1; at: number; /** The story's clock, see storyDay. */ hours: number; found: boolean; /** The room you played in, so that the same friend can come back by the same link. */ code?: string; /** The scene of the story (scenes.ts), and where you have stopped for good. */ sc?: number; stood?: Stood[]; /** How far into that scene, at its last calm moment (Mark in story.ts). `at` and `hours` are of that moment too. */ mk?: number[] }
const KEY = 'tr.story';
export const kept = (): Kept | null => { try { const q = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Kept | null; return q?.v === 1 && Number.isFinite(q.at) && Number.isFinite(q.hours) ? q : null; } catch { return null; } };
export const keep = (q: Kept | null) => { try { if (q) localStorage.setItem(KEY, JSON.stringify(q)); else localStorage.removeItem(KEY); } catch { /* private window: it lasts until the page is closed */ } };
/** What the game does when something is chosen. `fresh`: from the beginning. */
export interface Acts { begin(fresh: boolean): void; settings(): void; racing(): void; /** The first thing pressed: from here on there may be sound. */ wake(): void; tick(): void; /** The friend has got in. */ arrived(): void; /** The screen goes dark. */ leave(): void }
const CREDITS: [string, string][] = [
  ['Tramontane', 'A game by 0xWerz. The engine, the car physics, the coast, the two people in the car and their story were made for it.'],
  ['The cars', 'Built on models by Lexyc16 (Datsun 240Z), Martin Trafas (Mistral) and Socksthecat (Silvia S15), CC BY 4.0, all changed for this game.'],
  ['The people', 'Bodies made with MakeHuman and MPFB. Clothes by Mindfront, Elvaerwyn and punkduck, CC BY.'],
  ['The land', 'Trees, ground, rock and walls from scans by Poly Haven and ambientCG, public domain.'],
  ['The music', 'Written for this game and put together from single notes played by real musicians, recorded by Versilian Studios (VSCO 2 Community Edition), public domain.'],
  ['The sound', 'Real recordings, given to everyone by the people who made them. Each one is named in the full list.'] ];
export class Front extends Film {
  readonly pages: Pages; private seats = plan(); private wrong = make('p', 'wrong'); /** Going to black, and since when. */ private dark = -1; private woken = false;
  constructor(car: Car, track: Track, land: Ground, body: ArrayLike<number>, head: number[], private duo: Duo, private past: Kept | null, private place: string, private acts: Acts, /** Came by a friend's link. */ private guest: boolean) {
    super(car, track, land, body, head); this.t = 0; document.body.classList.add('filming'); this.pages = new Pages(() => acts.tick()); this.pages.title(); this.pages.el.addEventListener('pointerdown', () => { if (!this.woken) this.wake(); }); }
  /** The first key, click or button. */
  wake() { if (this.woken) return; this.woken = true; this.duo.wake(); this.acts.wake(); if (this.guest && this.duo.on) this.lobby(); else this.main(); }
  key(e: KeyboardEvent) { if (this.dark >= 0) return true; if (!this.woken) { if (/^(Shift|Control|Alt|Meta|CapsLock)/.test(e.key)) return true; e.preventDefault(); this.wake(); return true; } return this.pages.key(e); }
  press(k: string) { if (this.dark >= 0) return true; if (!this.woken) { this.pages.pad = true; this.wake(); return true; } return this.pages.press(k); }
  private main = (at = 0) => {
    const rows: Row[] = []; if (this.past) rows.push({ text: 'Continue', say: this.place, go: () => this.who(false) }); rows.push({ text: this.past ? 'New game' : 'Start game', say: this.past ? 'From the first night. What you have now is kept until you begin.' : 'A night drive to your father’s lighthouse, for two people in one car.', go: () => this.who(true) });
    const n = rows.length; rows.push({ text: 'Join a friend', say: 'They are in the car already, and gave you a code.', go: () => this.type() }, { text: 'Racing', say: 'Closed roads, lap times, and races against a friend.', go: () => this.acts.racing() }, { text: 'Settings', say: 'Sound, picture, driving and controls.', go: () => this.acts.settings() }, { text: 'Credits', say: 'Who made what.', go: () => this.names(n + 3) }); this.pages.show({ name: 'main', rows }, at); };
  /** With whom. */
  private who(fresh: boolean) {
    this.fresh = fresh; const back = () => this.main(this.past && fresh ? 1 : 0); this.pages.show({ name: 'who', head: 'Who is in the car?', dim: true, back, rows: [
      { text: 'A friend and me', say: 'One of you drives. The other sits beside them, keeps watch and reads the road. You see the same story together, from the first minute.', go: () => { this.duo.invite(fresh ? undefined : this.past?.code); void this.copy(); this.lobby(); } },
      { text: 'Only me', say: 'The other seat is played for you. A friend can still get in later.', go: () => this.start() }, { text: 'Back', go: back } ] }); }
  private fresh = true; private copied = false;
  private async copy() { this.copied = false; try { await navigator.clipboard.writeText(this.duo.link); this.copied = true; } catch { /* the code is on the screen */ } this.pages.fresh(); }
  /** The car, before you both set off. */
  private lobby() {
    const d = this.duo, code = make('p', 'code', d.code), leave = () => { d.leave(); this.main(); }, friend = () => d.ready ? 'in' : d.here ? 'coming' : 'none'; if (!d.on) { this.main(); return; }
    const lead: Page = { name: 'lobby', dim: true, side: this.seats.el, body: code, back: leave, head: () => d.ready ? 'Your friend is here' : d.here ? 'Your friend is on the way' : 'Waiting for your friend',
      lead: () => d.trouble || (d.ready ? 'Both of you are in the car.' : d.here ? `Their game is loading${d.loaded > 0 && d.loaded < 1 ? `, ${Math.round(d.loaded * 100)}%` : ''}. They have to press a key when it is there.` : `${this.copied ? 'The link is copied. Send it to them' : 'Send them the link'}, or read them this code. They open the game and get in.`),
      rows: [{ text: 'Set off', say: () => d.ready ? 'It begins for both of you at the same moment.' : 'As soon as your friend is in the car.', off: () => !d.ready, go: () => this.start() }, { text: 'Change places', say: () => d.drives ? 'You drive. Choose this to let your friend drive.' : 'Your friend drives. Choose this to drive yourself.', go: () => d.swap() }, { text: 'Copy the link again', say: () => d.link.replace(/^https?:\/\//, ''), go: () => void this.copy() }, { text: 'Go alone', say: 'The link goes on working: your friend can get in while you drive.', off: () => d.ready, go: () => this.start() }, { text: 'Back', go: leave }] };
    const guest: Page = { name: 'lobby', dim: true, side: this.seats.el, back: leave, head: () => d.here ? 'You are in the car' : 'Looking for your friend', lead: () => d.trouble || (d.here ? 'Your friend decides when you set off.' : 'Nobody is in this car yet. It starts as soon as they come back.'), rows: [{ text: 'Change places', say: () => d.drives ? 'You drive. Choose this to let your friend drive.' : 'Your friend drives. Choose this to drive yourself.', off: () => !d.here, go: () => d.swap() }, { text: 'Settings', say: 'Sound, picture, driving and controls.', go: () => this.acts.settings() }, { text: 'Get out', say: 'Back to the start.', go: leave }] };
    this.seats.set(d.drives, friend()); this.led = d.lead; this.full = d.ready; this.pages.show(d.lead ? lead : guest, d.lead ? d.ready ? 0 : 2 : 0); }
  private led = true; private full = false;
  /** Something about the friend changed. */
  changed() { const p = this.pages.page?.name; if (p !== 'lobby') return; if (!this.duo.on) { const why = this.duo.trouble; if (why) this.pages.show({ name: 'sorry', dim: true, head: 'That did not work', lead: why, rows: [{ text: 'All right', go: () => this.main() }], back: () => this.main() }); return; } if (this.led !== this.duo.lead || this.duo.ready !== this.full) { if (this.duo.ready && !this.full) this.acts.arrived(); this.lobby(); return; } this.seats.set(this.duo.drives, this.duo.ready ? 'in' : this.duo.here ? 'coming' : 'none'); this.pages.fresh(); }
  /** For whoever was given a code. */
  private type() {
    const box = make('div'), i = make('input'); i.type = 'text'; i.placeholder = 'code'; i.autocomplete = 'off'; i.spellcheck = false; i.maxLength = 120; i.setAttribute('aria-label', 'The code your friend gave you'); box.append(i, this.wrong); this.wrong.textContent = '';
    const go = () => { const c = codeIn(i.value); if (!c) { this.wrong.textContent = 'A code has six letters and numbers, like k7mq2p.'; i.focus(); return; } this.duo.join(c); this.lobby(); }; this.pages.show({ name: 'type', dim: true, head: 'Join a friend', lead: 'Type the code they gave you, or paste their link.', body: box, back: () => this.main(), rows: [{ text: 'Get in', go }, { text: 'Back', go: () => this.main() }] }); setTimeout(() => i.focus(), 60); }
  private names(at: number) { const box = make('div', 'who'); for (const [a, b] of CREDITS) box.append(make('h3', '', a), make('p', '', b)); const p = make('p'), a = make('a', '', 'The full list, with every name and licence'); a.href = 'https://github.com/0xWerz/tramontane/blob/main/CREDITS.md'; a.target = '_blank'; a.rel = 'noopener'; p.append(a); p.style.marginTop = '1.1em'; box.append(p); this.pages.show({ name: 'names', dim: true, head: 'Credits', body: box, back: () => this.main(at), rows: [{ text: 'Back', go: () => this.main(at) }] }); }
  private start() { this.acts.begin(this.fresh); }
  /** The screen goes dark, and it begins. Driving on alone needs no dark: the camera simply gets in. */
  leaving(black: boolean) { this.pages.close(); this.acts.leave(); if (black) this.dark = 0; }
  gone() { this.pages.close(); setTimeout(() => this.pages.el.remove(), 1200); }
  /** `since`: seconds since you chose to drive on, or below zero while it waits. The camera then settles behind the car while the engine catches. */
  frame(dt: number, cam: View, since: number) { if (this.done) return; this.t += dt; if (this.dark >= 0) { this.dark += dt; this.black.style.opacity = String(m.smooth(0, 1.35, this.dark)); } const k = since < 0 ? 0 : slow(m.clamp(since / 2.8, 0, 1)); this.shoot(SHOTS, 0, this.t, dt, cam, k); if (k >= 1) this.leave(); }
  /** Takes the picture away at once: the next one is a film of its own, or another place on the road. */ cutAway(up: number) { this.black.style.transition = `opacity ${up}s`; this.black.style.opacity = '0'; this.leave(); }
}
