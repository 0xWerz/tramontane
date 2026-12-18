// Lays a name and one plain line over some of the pictures from ads.mjs, in the site's own typeface, and cuts square and upright versions for feeds and stories. usage: node tools/ads-text.mjs
import { chromium } from 'playwright-core'; import fs from 'node:fs'; import path from 'node:path';
const src = 'art/ads/clean', out = 'art/ads/with-text'; fs.mkdirSync(out, { recursive: true });
/** pic: which picture. w, h: size in pixels. at: which part of the picture to keep when it is cropped (as CSS object-position). line: what it says under the name. side: which bottom corner the words sit in. */
const ADS = [
  { pic: '01-portrait-at-sunset', w: 2560, h: 1440, at: '50% 50%', line: 'A driving simulator that runs in your browser.', side: 'left' },
  { pic: '02-sunset-road', w: 2560, h: 1440, at: '50% 50%', line: 'One valley. Every hour of the day.', side: 'left' },
  { pic: '08-play-drift', w: 2560, h: 1440, at: '50% 50%', line: 'Real tyre physics. Nothing steers for you.', side: 'right', top: true },
  { pic: '12-play-cockpit-in-rain', w: 2560, h: 1440, at: '50% 50%', line: 'Rain on the glass, and less grip under the tyres.', side: 'right', top: true },
  { pic: '06-night-by-the-farm', w: 2560, h: 1440, at: '50% 50%', line: 'The sun and the moon keep your clock.', side: 'left' },
  { pic: '03-autumn-in-the-gale', w: 2560, h: 1440, at: '50% 50%', line: 'Four seasons, and a wind that pushes back.', side: 'left' },
  { pic: '01-portrait-at-sunset', w: 1440, h: 1440, at: '62% 50%', line: 'A driving simulator that runs in your browser.', side: 'left', tag: 'square' },
  { pic: '03-autumn-in-the-gale', w: 1440, h: 1440, at: '42% 50%', line: 'Four seasons, and a wind that pushes back.', side: 'left', tag: 'square' },
  { pic: '02-sunset-road', w: 1080, h: 1920, at: '47% 50%', line: 'One valley. Every hour of the day.', side: 'left', tag: 'story' },
  { pic: '06-night-by-the-farm', w: 1080, h: 1920, at: '79% 50%', line: 'Headlamps, stars and a lamp in every window.', side: 'left', tag: 'story' },
  { pic: '05-blue-hour', w: 1080, h: 1920, at: '47% 50%', line: 'The sun and the moon keep your clock.', side: 'left', tag: 'story' },
];
const b = await chromium.launch({ channel: 'chrome', headless: true }), font = fs.readFileSync('public/site/overpass.woff2').toString('base64');
for (const a of ADS) {
  const p = await b.newPage({ viewport: { width: a.w, height: a.h }, deviceScaleFactor: 1 }), img = fs.readFileSync(path.join(src, a.pic + '.jpg')).toString('base64'), u = Math.min(a.w, a.h) / 100, tall = a.h > a.w;
  await p.setContent(`<style>@font-face { font-family: Overpass; src: url(data:font/woff2;base64,${font}); font-weight: 100 900; } * { margin: 0; } body { width: ${a.w}px; height: ${a.h}px; overflow: hidden; background: #000; font-family: Overpass, sans-serif; color: #fff; }
    img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: ${a.at}; }
    .shade { position: absolute; left: 0; right: 0; ${a.top ? 'top: 0' : 'bottom: 0'}; height: ${tall ? 34 : 42}%; background: linear-gradient(${a.top ? 'to bottom' : 'to top'}, rgba(8, 10, 14, .62), rgba(8, 10, 14, .30) 45%, rgba(8, 10, 14, 0)); }
    .words { position: absolute; ${a.side}: ${u * 5.2}px; ${a.top ? `top: ${u * 5}px` : `bottom: ${u * (tall ? 9 : 5)}px`}; max-width: ${tall ? 82 : 60}%; text-shadow: 0 1px 18px rgba(0, 0, 0, .35); text-align: ${a.side}; }
    h1 { font-size: ${u * (tall ? 9.4 : 6.6)}px; font-weight: 750; letter-spacing: -.03em; line-height: 1; } p { font-size: ${u * (tall ? 3.5 : 2.5)}px; font-weight: 400; line-height: 1.3; margin-top: ${u * 1.5}px; opacity: .96; text-wrap: balance; } small { display: block; font-size: ${u * (tall ? 2.5 : 1.75)}px; font-weight: 500; margin-top: ${u * 1.9}px; opacity: .8; letter-spacing: .01em; }</style>
    <img src="data:image/jpeg;base64,${img}"><div class="shade"></div><div class="words"><h1>Tramontane</h1><p>${a.line}</p><small>tramontane.werz.xyz</small></div>`);
  await p.evaluate(() => document.fonts.ready); const f = `${out}/${a.pic}${a.tag ? '-' + a.tag : ''}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 93 }); console.log(f, `${a.w}x${a.h}`); await p.close();
}
await b.close();
