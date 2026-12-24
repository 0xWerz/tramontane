/**
 * Keeps frames evenly spaced. A screen refreshes on a fixed beat, and a picture that takes one and a half beats to draw would be held for one beat, then two,
 * then one: the eye sees that as stutter even at high frame rates. So this picks the fastest whole number of beats the machine can always keep to, and stays there.
 * It never starts a third picture while two are still being drawn: every one that waits shows what the player did that much later.
 * On a fast screen a beat is so short that being one out cannot be seen. There it simply starts a picture whenever fewer than two are still being drawn, which is as fast as the machine goes.
 */
export class Pace {
  /** Length of one screen refresh, in ms, and how many of them each picture is shown for. */
  beat = 1000 / 60; every = 1; private gaps: number[] = []; private last = 0; private shown = 0; private due = 0; private slow = 0; private fast = 0; private n = 0;
  /** A screen faster than about 165 Hz. */ get quick() { return this.beat < 6; }
  /** Call on every screen refresh, with how many pictures are still being drawn. Returns the seconds this picture covers, or 0 to leave the last one up. */
  next(now: number, drawing = 0): number {
    const gap = now - this.last; this.last = now; if (gap > 2 && gap < 60) { this.gaps.push(gap); if (this.gaps.length > 90) this.gaps.shift(); if (this.gaps.length % 15 === 0) { const s = [...this.gaps].sort((a, b) => a - b), one = s.filter(g => g < s[Math.floor(s.length * .12)] * 1.35), q = one.reduce((a, b) => a + b, 0) / one.length; this.beat += (q - this.beat) * (Math.abs(q - this.beat) > 1 ? 1 : .2); } }
    if (!this.shown || gap > 250) { this.shown = now; this.due = 0; return this.beat / 1000; } this.due += Math.max(1, Math.round(gap / this.beat)); if (drawing >= 2 || (!this.quick && this.due < this.every)) return 0; this.due = 0; const real = now - this.shown; this.shown = now; const beats = Math.max(1, Math.round(real / this.beat)), even = beats * this.beat; return (Math.abs(real - even) < this.beat * .3 ? even : real) / 1000;
  }
  /** Tell it what the last pictures cost to draw, in ms. */
  cost(ms: number) { if (this.quick) { this.every = 1; this.slow = this.fast = 0; return; } if (!(ms > 0) || ++this.n % 20) return; const need = Math.max(1, Math.ceil(ms * 1.10 / this.beat - .02)), easy = this.every > 1 && ms * 1.28 < (this.every - 1) * this.beat; this.slow = need > this.every ? this.slow + 1 : 0; this.fast = easy ? this.fast + 1 : 0; if (this.slow >= 3) { this.every = Math.min(8, need); this.slow = this.fast = 0; } else if (this.fast >= 9) { this.every--; this.fast = 0; } }
}
