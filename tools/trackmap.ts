// Draws the circuit as a plain pixel image, so no SVG renderer is involved. Colour shows corner tightness.
import fs from 'node:fs'; import { Track } from '../src/game/track';
const t = new Track(), S = 620, b = Buffer.alloc(S * S * 3, 238), put = (x: number, y: number, r: number, c: number[]) => { for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (i * i + j * j <= r * r) { const X = Math.round(x + i), Y = Math.round(y + j); if (X >= 0 && Y >= 0 && X < S && Y < S) b.set(c, (Y * S + X) * 3); } };
for (let i = 0; i < t.n; i++) { const r = 1 / Math.max(Math.abs(t.k[i]), 1e-4); put((t.x[i] + 800) * S / 1600, (t.z[i] + 800) * S / 1600, 3, r < 50 ? [216, 68, 47] : r < 100 ? [232, 150, 58] : [61, 107, 72]); } put((t.x[0] + 800) * S / 1600, (t.z[0] + 800) * S / 1600, 8, [30, 30, 30]);
fs.writeFileSync('art/shots/track.ppm', Buffer.concat([Buffer.from(`P6 ${S} ${S} 255\n`), b]));
