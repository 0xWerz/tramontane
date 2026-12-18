// Pictures for showing the game off: every one is a frame the game itself drew, some from film cameras, some exactly as you play it with the speedometer and map on. usage: DIST=dist-next node tools/ads.mjs [name ...]
import { chromium } from 'playwright-core'; import fs from 'node:fs'; import path from 'node:path';
const dist = path.resolve(process.env.DIST ?? 'dist'), out = process.env.OUT ?? 'art/ads/raw', only = process.argv.slice(2), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.css': 'text/css', '.flac': 'audio/flac' }; fs.mkdirSync(out, { recursive: true });
const stuntSrc = fs.readFileSync('tools/film/stunt.mjs', 'utf8').replace(/export /g, ''), P = JSON.parse(fs.readFileSync('tools/film/stunt.json', 'utf8'));
/** What each picture is: the sky, where on the road, how the car is driven (frames at 60 a second), where the camera is (in the car's own terms: left, up, forward, in metres), and whether the player's display is on. */
const SHOTS = [
  { name: '01-sunset-road', sky: 'hour=sunset&season=summer&weather=clear', at: 1085, drive: 300 },
  { name: '02-golden-portrait', sky: 'hour=sunset&season=summer&weather=clear', at: 1100, drive: 0, cam: 'eye=-2.7,.62,4.3&look=0,.55,.2&fov=.5' },
  { name: '03-blue-hour', sky: 'hour=dawn&season=summer&weather=clear', at: 1085, drive: 330, view: 1 },
  { name: '04-night-farm', sky: 'hour=night&season=summer&weather=clear', at: 1960, drive: 0 },
  { name: '05-rain-at-dusk', sky: 'hour=dusk&season=summer&weather=rain', at: 1060, drive: 300, hud: true, push: .4 },
  { name: '06-cockpit-in-rain', sky: 'hour=dusk&season=summer&weather=rain', at: 1060, drive: 300, hud: true, view: 3, push: .4 },
  { name: '07-drift', sky: 'hour=afternoon&season=summer&weather=clear', stunt: [150, 175, 200, 225, 250], hud: true },
  { name: '08-autumn-gale', sky: 'hour=sunset&season=autumn&weather=gale', at: 380, drive: 400, cam: 'eye=3.9,.42,2.6&look=0,.62,.1&fov=.62' },
  { name: '09-midday-valley', sky: 'hour=noon&season=summer&weather=clear', at: 2250, drive: 360, cam: 'eye=-2.2,3.4,-9&look=0,.6,9&fov=.85' },
  { name: '10-telemetry', sky: 'hour=afternoon&season=summer&weather=clear', at: 820, drive: 420, hud: true, tele: true },
  { name: '11-night-rain-speed', sky: 'hour=night&season=summer&weather=rain', at: 380, drive: 250, hud: true, push: .42, view: 1 },
  { name: '12-winter-morning', sky: 'hour=morning&season=winter&weather=clear', at: 1085, drive: 300, view: 1 },
  { name: '13-through-the-wheat', sky: 'hour=afternoon&season=summer&weather=clear', at: 380, drive: 240, hud: true, field: true },
  { name: '14-night-headlamps', sky: 'hour=night&season=autumn&weather=clear', at: 380, drive: 420, cam: 'eye=-1.6,.7,6.2&look=0,.55,0&fov=.6' },
];
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-webgpu', '--use-angle=metal', '--enable-gpu'] });
for (const s of SHOTS) {
  if (only.length && !only.some(o => s.name.includes(o))) continue; const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 }); p.on('pageerror', e => console.log(s.name, '[pageerror]', e.message)); p.on('console', m => m.type() === 'error' && console.log(s.name, '[error]', m.text().slice(0, 300)));
  await p.addInitScript(() => { navigator.getGamepads = () => []; localStorage.setItem('tr.view', '0'); });
  await p.route('**/*', r => { const f = path.join(dist, decodeURIComponent(new URL(r.request().url()).pathname)); return f.startsWith(dist) && fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({ body: fs.readFileSync(f), contentType: types[path.extname(f)] ?? 'application/octet-stream' }) : r.fulfill({ status: 404, body: '' }); });
  await p.goto(`https://game.test/play.html?film&${s.hud ? '' : 'hud0&'}${s.sky}&at=${s.at ?? 0}${s.view !== undefined ? '&view=' + s.view : ''}${s.cam ? '&' + s.cam : ''}`); await p.waitForFunction(() => window.tr?.loaded, null, { timeout: 120000 });
  await p.evaluate(() => { for (const q of ['#load', '#title']) document.querySelector(q)?.remove(); const st = document.createElement('style'); st.textContent = '#keys, #fps, #skill { visibility: hidden !important }'; document.head.append(st); for (const e of document.querySelectorAll('button')) e.style.display = 'none'; const T = window.tr; T.t = 0; T.run = (n = 1) => { for (let i = 0; i < n; i++) T.tick(T.t += 1000 / 60); }; T.run(3); }); await p.waitForTimeout(700); /* the sky's light is measured a moment after it is drawn */
  const shoot = async tag => { await p.evaluate(async () => { await window.tr.device.queue.onSubmittedWorkDone(); window.tr.run(1); }); await p.waitForTimeout(120); const f = `${out}/${s.name}${tag}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 95 }); const st = await p.evaluate(() => ({ kmh: Math.round(window.tr.car.speed * 3.6), slide: Math.round(window.tr.car.beta * 57.3) })); console.log(f, `${st.kmh} km/h, sliding ${st.slide} deg`); };
  if (s.stunt) { await p.evaluate(([src, P]) => { const T = window.tr, { stunt, START } = new Function(src + ';return { stunt, START }')(); T.car.place(START); const d = stunt(T.track, T.pilot, P); T.drive = c => d(c, 1 / 60); T.run(1); }, [stuntSrc, P]); let done = 0; const marks = await p.evaluate(() => { const T = window.tr, got = []; for (let i = 0; i < 1500; i++) { T.run(1); if (Math.abs(T.car.beta) > .3 && T.car.speed > 12) { got.push(i); if (got.length > 3) break; } } return got; }); console.log('  slide begins after', marks[0], 'frames'); for (const k of s.stunt) { await p.evaluate(n => window.tr.run(n), k - done - (done ? 0 : 0)); done = k; await shoot('-' + k); } }
  else { await p.evaluate(([s]) => { const T = window.tr; if (s.tele) T.tele.set(true); if (!s.drive) { T.drive = () => ({ throttle: 0, brake: 0, steer: 0, hand: true, analog: true }); T.run(40); return; } let n = 0; T.drive = c => { n++; const d = T.pilot(c, T.track, s.push ?? .66); if (s.field && n > 150) return { ...d, steer: n < 200 ? -.5 : n < 222 ? .35 : 0, throttle: .8, brake: 0 }; return d; }; T.run(s.drive); }, [s]); await shoot(''); }
  await p.close();
}
await b.close();
