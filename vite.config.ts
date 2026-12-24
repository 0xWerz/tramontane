import { defineConfig, type Plugin } from 'vite';
import fs from 'node:fs'; import path from 'node:path'; import { gzipSync } from 'node:zlib'; import { plait } from './src/engine/plait';
/** The big files go out gzipped, and the models with their numbers put in a better order first (engine/plait.ts): less than half the download, and the host takes no file over 25 MiB. The game undoes it (engine/assets.ts). */
const squeeze = (): Plugin => { let out = 'dist'; return { name: 'squeeze', apply: 'build', configResolved(c) { out = path.resolve(c.root, c.build.outDir); }, closeBundle() {
  const cars = path.join(out, 'assets/cars'), lite = path.join(out, 'assets/lite'), folk = path.join(out, 'assets/folk'), all = [...(fs.existsSync(folk) ? fs.readdirSync(folk).filter(f => f.endsWith('.bin')).map(f => path.join(folk, f)) : []), path.join(out, 'assets/sky.hdr'), path.join(out, 'assets/land/things.bin'), path.join(out, 'assets/plants.bin'), ...(fs.existsSync(cars) ? fs.readdirSync(cars).filter(f => f.endsWith('.bin')).map(f => path.join(cars, f)) : []), ...(fs.existsSync(lite) ? fs.readdirSync(lite).map(f => path.join(lite, f)) : [])];
  for (const f of all) if (fs.existsSync(f)) { const b = fs.readFileSync(f); if (b.readUInt16BE(0) !== 0x1f8b) fs.writeFileSync(f, gzipSync(f.endsWith('.bin') && !f.startsWith(folk) ? plait(b, q => gzipSync(q, { level: 1 }).length) : b, { level: 9 })); }
} }; };
// index.html introduces the game, play.html is the game.
export default defineConfig({ base: './', plugins: [squeeze()], build: { target: 'esnext', copyPublicDir: !process.env.NOPUBLIC, /* a quick look serves public/ as it is */ assetsInlineLimit: 0, rolldownOptions: { input: { index: 'index.html', play: 'play.html' } } } });
