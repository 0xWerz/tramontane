// Every part that is still on a moving car must be drawn exactly where the car is now, dented or not, and not where it was a frame ago.
import { expect, test } from 'bun:test'; import fs from 'node:fs'; import { Parts, type PartHead } from '../src/game/parts'; import { CARS } from '../src/sim/cars'; import type { Car } from '../src/game/car';
for (const { id } of CARS.filter(q => fs.existsSync(`public/assets/cars/${q.id}.bin`))) for (const dented of [false, true]) test(`${id}: nothing trails behind${dented ? ' with a dent' : ''}`, () => {
  const raw = fs.readFileSync(`public/assets/cars/${id}.bin`), head = JSON.parse(raw.subarray(raw.indexOf('{'), 4 + raw.readUInt32LE(0)).toString('utf8')), spec = CARS.find(q => q.id === id)!, car = { spec, p: [0, 0, 0], v: [0, 0, 0], w: [0, 0, 0], R: [1, 0, 0, 0, 1, 0, 0, 0, 1], hcg: .5, zcg: 0, wheels: [], level: () => 0 } as unknown as Car, parts = new Parts(head.parts as PartHead[], car, head.box, head.body), b = new Float32Array(64 * 16);
  if (dented) parts.hit([0, .45, 2.1], [0, 0, -1], 1.6, .8); const at = (z: number) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, z, 1]); parts.pose(b, at(0)); const still = b.slice(); parts.pose(b, at(2.5));
  for (const q of parts.list) if (q.on === 0 && q.h.bone > 4) expect([q.h.name, +(b[q.h.bone * 16 + 14] - still[q.h.bone * 16 + 14]).toFixed(3)]).toEqual([q.h.name, 2.5]);
});
