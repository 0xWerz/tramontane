import { defineConfig, type Plugin } from 'vite';
import fs from 'node:fs'; import path from 'node:path'; import { gzipSync } from 'node:zlib';
/** Models go out gzipped: less than half the download, and the host takes no file over 25 MiB. The game unpacks them itself (engine/assets.ts). */
const squeeze = (): Plugin => { let out = 'dist'; return { name: 'squeeze', apply: 'build', configResolved(c) { out = path.resolve(c.root, c.build.outDir); }, closeBundle() {
  const cars = path.join(out, 'assets/cars'), all = [path.join(out, 'assets/plants.bin'), ...(fs.existsSync(cars) ? fs.readdirSync(cars).filter(f => f.endsWith('.bin')).map(f => path.join(cars, f)) : [])];
  for (const f of all) if (fs.existsSync(f)) { const b = fs.readFileSync(f); if (b.readUInt16BE(0) !== 0x1f8b) fs.writeFileSync(f, gzipSync(b, { level: 9 })); }
} }; };
// index.html introduces the game, play.html is the game.
export default defineConfig({ base: './', plugins: [squeeze()], build: { target: 'esnext', copyPublicDir: !process.env.NOPUBLIC, /* a quick look serves public/ as it is */ assetsInlineLimit: 0, rolldownOptions: { input: { index: 'index.html', play: 'play.html' } } } });
