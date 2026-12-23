// Turns a lossless picture into the AVIF the game loads. The settings were picked by measuring: every kind comes out closer to the scan than the JPEGs used before (rms error per channel), at 60% of the size.
// Colour goes through the usual luma and chroma. Normals, roughness, height and shade are numbers, not colour: their channels stay apart (matrix 0), or one would smear into the next.
// usage: bun tools/avif.mjs <in.png> <out.avif> <kind>   kinds: gc gn gh (ground colour, normal + roughness, height + shade), pc pn (plants)
import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
export const KINDS = { gc: [76, 1], gn: [60, 0], gh: [60, 0], pc: [78, 1], pn: [72, 0] };
export const avif = (png, out, kind) => { const [q, m] = KINDS[kind]; execFileSync('avifenc', ['-q', String(q), '-s', '4', '-j', '3', '-y', '444', '--cicp', `1/13/${m}`, '-r', 'full', '--ignore-icc', '--ignore-exif', '--ignore-xmp', png, out], { stdio: ['ignore', 'pipe', 'pipe'] }); return fs.statSync(out).size; };
if (import.meta.main) console.log((avif(...process.argv.slice(2, 5)) / 1e6).toFixed(2), 'MB', process.argv[3]);
