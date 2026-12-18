/** Where the sun and moon are, what colour their light is by the time it reaches the valley, and what the weather is doing.
 * The valley sits at 42.6 degrees north, where the tramontane blows. Everything is worked out from the date and the hour, the way an almanac would. */
export type Hour = 'clock' | 'dawn' | 'morning' | 'noon' | 'afternoon' | 'sunset' | 'dusk' | 'night';
export type Season = 'calendar' | 'spring' | 'summer' | 'autumn' | 'winter';
export type Weather = 'auto' | 'clear' | 'gale' | 'rain';
export const HOURS: [Hour, string][] = [['clock', 'By my clock'], ['dawn', 'Dawn'], ['morning', 'Morning'], ['noon', 'Midday'], ['afternoon', 'Late afternoon'], ['sunset', 'Sunset'], ['dusk', 'Dusk'], ['night', 'Night']];
export const SEASONS: [Season, string][] = [['calendar', 'By the calendar'], ['spring', 'Spring'], ['summer', 'Summer'], ['autumn', 'Autumn'], ['winter', 'Winter']];
export const WEATHERS: [Weather, string][] = [['auto', 'Changes by itself'], ['clear', 'Clear and calm'], ['gale', 'Tramontane (gale)'], ['rain', 'Rain']];
type V3 = [number, number, number];
const RAD = Math.PI / 180, LAT = 42.6 * RAD, RG = 6360, RT = 6460, ALT = .25, HR = 8, HM = 1.2, MG = .62;
/** The air at eight wavelengths, 410 to 690 nm: how strongly it scatters (Rayleigh, as 1 / wavelength^4), how strongly ozone absorbs (its Chappuis band), and how the eight add up to red, green and blue. The same tables are in sky.wgsl, where the reasons are given. */
const BR = [.0439047, .0302549, .021521, .0157233, .011753, .00896039, .00695013, .00547331], BO = [2.76618e-05, .000116179, .000533872, .0013001, .00248956, .00260346, .00138309, .000650051], NB = 8, BMS = [.0761064, .0674317, .060365, .0545107, .049591, .0454058, .0418074, .0386845], BME = [.0838009, .0742491, .066468, .0600218, .0546047, .0499964, .0460342, .0425955];
const TO_RGB = [[.0212093, .0416973, -.170156, -.240323, .348642, .73134, .251181, .0164098], [-.0212399, -.0672222, .175756, .538163, .384842, .0145549, -.0248949, .0000408533], [.151857, .736358, .222619, -.0365832, -.0532855, -.018014, -.00258128, -.000369958]];
const rgb = (v: number[]): V3 => TO_RGB.map(r => Math.max(0, r.reduce((s, w, i) => s + w * v[i], 0))) as V3;
/** The sun in the sky photograph the valley is lit by, and the light it gives there. Everything else is measured against this moment. */
export const REF_SUN: V3 = [-.7881, .2236, -.5735], REF_COLOR: V3 = [4.1, 2.85, 1.65], REF_EL = Math.asin(REF_SUN[1]), SUN_POWER = 32;
const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x)), smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const hit = (p: V3, d: V3, R: number) => { const b = dot(p, d), q = b * b - (dot(p, p) - R * R); return q < 0 ? [-1, -1] : [-b - Math.sqrt(q), -b + Math.sqrt(q)]; };
/** How much of each wavelength gets from the top of the air to a point, along a direction. Nothing, if the Earth is in the way. */
function passes(p: V3, d: V3, n: number) { const out = new Array<number>(NB).fill(0); if (hit(p, d, RG)[0] > 0) return out; const far = hit(p, d, RT)[1], od = new Array<number>(NB).fill(0); for (let i = 0; i < n; i++) { const s = far * (i + .5) / n, h = Math.hypot(p[0] + d[0] * s, p[1] + d[1] * s, p[2] + d[2] * s) - RG, r = Math.exp(-h / HR), m = Math.exp(-h / HM), z = Math.max(0, 1 - Math.abs(h - 25) / 15); for (let c = 0; c < NB; c++) od[c] += (BR[c] * r + BME[c] * m + BO[c] * z) * far / n; } for (let c = 0; c < NB; c++) out[c] = Math.exp(-od[c]); return out; }
/** The colour of sunlight by the time it reaches the valley from this height above the horizon. Blue goes first: that is why a low sun is orange. */
export function through(el: number): V3 { return rgb(passes([0, RG + ALT, 0], [Math.cos(el), Math.sin(el), 0], 48)); }
/** Brightness of the clear sky in one direction for a sun in another: sunlight scattered once by the air on its way down, plus a rough share for light scattered more than once.
 * Only used to judge how much light there is for the camera; the sky you see is worked out properly on the graphics chip (sky.wgsl). */
export function sky(view: V3, sun: V3): V3 {
  const o: V3 = [0, RG + ALT, 0], g = hit(o, view, RG); let t1 = hit(o, view, RT)[1]; if (g[0] > 0) t1 = g[0];
  const mu = dot(view, sun), pr = 3 / (16 * Math.PI) * (1 + mu * mu), pm = 3 / (8 * Math.PI) * (1 - MG * MG) * (1 + mu * mu) / ((2 + MG * MG) * (1 + MG * MG - 2 * MG * mu) ** 1.5), L = new Array<number>(NB).fill(0), T = new Array<number>(NB).fill(1), n = 16;
  for (let i = 0; i < n; i++) {
    const a = (i / n) ** 2, b = ((i + 1) / n) ** 2, t = t1 * (a + b) / 2, ds = t1 * (b - a), p: V3 = [o[0] + view[0] * t, o[1] + view[1] * t, o[2] + view[2] * t], R = Math.hypot(...p), h = R - RG, r = Math.exp(-h / HR), m = Math.exp(-h / HM), z = Math.max(0, 1 - Math.abs(h - 25) / 15), Ts = passes(p, sun, 8), amb = .1 * Math.exp(-h / 9) * clamp((dot(sun, p) / R + .22) / .5, 0, 1) ** 1.5 / (4 * Math.PI);
    for (let c = 0; c < NB; c++) { const ext = BR[c] * r + BME[c] * m + BO[c] * z, S = (BR[c] * r * pr + BMS[c] * m * pm) * Ts[c] + (BR[c] * r + BMS[c] * m) * amb, tr = Math.exp(-ext * ds); L[c] += T[c] * S * (1 - tr) / Math.max(ext, 1e-9); T[c] *= tr; }
  }
  return rgb(L);
}
/** Light falling on level ground from the whole clear sky, for a sun at this height. */
function skylight(sun: V3): V3 { const s: V3 = [0, 0, 0], dirs: V3[] = [[0, 1, 0]]; for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3, e = 35 * RAD; dirs.push([Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)]); } for (const d of dirs) { const L = sky(d, sun); for (let c = 0; c < 3; c++) s[c] += L[c] * d[1]; } const k = Math.PI / (1 + 6 * Math.sin(35 * RAD)); return [s[0] * k, s[1] * k, s[2] * k]; }
export const REF_DIRECT: V3 = [0, 0, 0]; const T_REF = through(REF_EL), SKY_REF = skylight(REF_SUN), GROUND_REF = [0, 1, 2].map(c => SUN_POWER * (T_REF[c] * REF_SUN[1] + SKY_REF[c])) as V3; for (let c = 0; c < 3; c++) REF_DIRECT[c] = SUN_POWER * T_REF[c] * REF_SUN[1];
/** Height and compass bearing of a body from its declination and hour angle, at the valley's latitude. */
function place(decl: number, H: number) { const s = Math.sin(LAT) * Math.sin(decl) + Math.cos(LAT) * Math.cos(decl) * Math.cos(H), el = Math.asin(clamp(s, -1, 1)), az = Math.atan2(-Math.cos(decl) * Math.sin(H), Math.sin(decl) * Math.cos(LAT) - Math.cos(decl) * Math.sin(LAT) * Math.cos(H)); return { el, az }; }
const declOf = (day: number) => 23.44 * RAD * Math.sin(2 * Math.PI * (284 + day) / 365);
/** The photograph was taken on a summer evening. The compass is turned so that the real sun stands exactly where the photograph has it at that moment. */
const REF_DAY = 172, REF_H = (() => { let lo = 0, hi = Math.PI; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (place(declOf(REF_DAY), m).el > REF_EL) lo = m; else hi = m; } return lo; })(), REF_AZ = place(declOf(REF_DAY), REF_H).az, REF_PHI = Math.atan2(REF_SUN[2], REF_SUN[0]);
const toWorld = (q: { el: number; az: number }): V3 => { const f = REF_PHI + (q.az - REF_AZ); return [Math.cos(q.el) * Math.cos(f), Math.sin(q.el), Math.cos(q.el) * Math.sin(f)]; };
export interface Sky {
  /** Nothing differs from the photograph: the original picture and light are used untouched. */ same: boolean;
  sun: V3; sunEl: number; moon: V3; moonLit: number; /** The one light that casts shadows (sun, or moon once the sun is well down) and its colour. */ light: V3; color: V3; /** Strength of each body's glow in the air, in the photograph's units. */ sunPower: V3; moonPower: V3; /** What the sun's and the moon's own discs look like. */ sunDisc: V3; moonDisc: number;
  /** Sun and moon light falling straight on level ground, in the photograph's units: the far hills are relit by it. */ direct: V3; /** 0 by day, 1 in full night. */ night: number; /** Sky covered by cloud, 0 to 1, and the colour of the cloud layer. */ cover: number; deck: V3; /** How wet the ground is and how hard it is raining, 0 to 1. */ wet: number; rain: number; /** Wind: 1 is the usual breeze. */ wind: number;
  /** Camera exposure for this much light, 1 being the photograph's afternoon. */ exposure: number; /** Haze: 1 is the usual. */ haze: number; /** Day of the year, and how far each season has taken hold. */ day: number; green: number; gold: number; bare: number; /** Lamps wanted. */ lamps: number; stars: number;
}
export interface Ask { hour: Hour; season: Season; weather: Weather }
/** Weather that changes by itself: decided by the date and hour, so two people looking at the same moment see the same sky. */
function auto(date: Date): 'clear' | 'gale' | 'rain' { const k = Math.floor(date.getTime() / 3.6e6 / 3), h = Math.abs(Math.sin(k * 12.9898 + 4.1) * 43758.5453) % 1; return h < .58 ? 'clear' : h < .82 ? 'gale' : 'rain'; }
export function almanac(ask: Ask, date = new Date()): Sky {
  const start = new Date(date.getFullYear(), 0, 0).getTime(), dayNow = Math.floor((date.getTime() - start) / 864e5), day = ask.season === 'calendar' ? dayNow : { spring: 105, summer: 172, autumn: 290, winter: 355 }[ask.season], decl = declOf(day);
  const dst = (Math.max(new Date(date.getFullYear(), 0, 1).getTimezoneOffset(), new Date(date.getFullYear(), 6, 1).getTimezoneOffset()) - date.getTimezoneOffset()) / 60; let hour = date.getHours() + date.getMinutes() / 60 + date.getSeconds() / 3600 - dst;
  // a named hour is found by the height of the sun, so "sunset" is sunset in every season
  const when = (el: number, pm: boolean) => { let lo = pm ? 12 : 0, hi = pm ? 24 : 12; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2, up = place(decl, (m - 12) * 15 * RAD).el > el; if (up === pm) lo = m; else hi = m; } return (lo + hi) / 2; };
  if (ask.hour !== 'clock') hour = { dawn: when(-3.5 * RAD, false), morning: when(Math.min(26 * RAD, place(decl, 0).el - .05), false), noon: 12, afternoon: when(REF_EL, true), sunset: when(2.2 * RAD, true), dusk: when(-5.5 * RAD, true), night: 23.99 }[ask.hour];
  const H = (hour - 12) * 15 * RAD, sp = place(decl, H); let sun = toWorld(sp), sunEl = sp.el; const original = ask.hour === 'afternoon'; if (original) { sun = [...REF_SUN]; sunEl = REF_EL; }
  // the moon: it runs behind the sun by its age, and rides high when the sun rides low
  const age = ask.hour === 'night' ? .5 : (((date.getTime() / 864e5 - 10962.76) / 29.530588) % 1 + 1) % 1, mp = place(decl * Math.cos(2 * Math.PI * age), H - 2 * Math.PI * age), moon = toWorld(mp), moonLit = (1 - Math.cos(2 * Math.PI * age)) / 2;
  const kind = ask.weather === 'auto' ? auto(date) : ask.weather, rain = kind === 'rain' ? 1 : 0, cover = kind === 'rain' ? .96 : 0, wind = kind === 'gale' ? 3.2 : kind === 'rain' ? 1.6 : 1;
  const T = through(Math.max(sunEl, -.02)), up = smooth(-1.3 * RAD, .5 * RAD, sunEl), Tm = through(Math.max(mp.el, 0)), moonUp = smooth(0, 4 * RAD, mp.el), night = smooth(-2 * RAD, -9 * RAD, sunEl), direct = 1 - cover * .985;
  const sunColor = [0, 1, 2].map(c => REF_COLOR[c] * T[c] / T_REF[c] * up * direct) as V3, tint = [.62, .86, 1.32], moonColor = [0, 1, 2].map(c => REF_COLOR[c] * Tm[c] / T_REF[c] * .034 * (.25 + .75 * moonLit) * moonUp * tint[c] * smooth(-1.5 * RAD, -7 * RAD, sunEl) * direct) as V3, useSun = sunEl > -1.4 * RAD;
  const sunPower = [SUN_POWER, SUN_POWER, SUN_POWER] as V3, mk = SUN_POWER * .0075 * (.2 + .8 * moonLit), moonPower = [mk * tint[0], mk * tint[1], mk * tint[2]] as V3;
  // light on level ground, for relighting the far hills and for setting the camera: direct light, plus the sky, plus a floor of starlight
  const skyNow = skylight(sun), skyMoon = mp.el > -.1 ? skylight(moon) : [0, 0, 0], ground = [0, 1, 2].map(c => (SUN_POWER * (T[c] * Math.max(sun[1], 0) * up + skyNow[c]) + moonPower[c] * (Tm[c] * Math.max(moon[1], 0) * moonUp + skyMoon[c])) * (1 - cover * .72) + .0016 * tint[c]) as V3, straight = [0, 1, 2].map(c => (SUN_POWER * T[c] * Math.max(sun[1], 0) * up + moonPower[c] * Tm[c] * Math.max(moon[1], 0) * moonUp) * direct) as V3;
  const lum = (v: number[]) => v[0] * .2126 + v[1] * .7152 + v[2] * .0722, r = lum(ground) / lum(GROUND_REF), deg = sunEl / RAD, LOOK = [[-18, .012], [-12, .016], [-9, .03], [-6, .10], [-3.5, .22], [0, .42], [2.2, .55], [6, .78], [12.92, 1]]; let want = Math.max(1, r ** .14); /* how bright the picture should end up, against the photograph's afternoon: the camera opens up as the light goes, but twilight still looks like twilight and night stays night */ if (deg < 12.92) { let i = 1; while (i < LOOK.length - 1 && LOOK[i][0] < deg) i++; const [a, b] = [LOOK[i - 1], LOOK[i]], t = clamp((deg - a[0]) / (b[0] - a[0]), 0, 1); want = a[1] * (b[1] / a[1]) ** t; } want = Math.max(want, .075 * (.25 + .75 * moonLit) * moonUp * smooth(-3 * RAD, -9 * RAD, sunEl)) * (1 - .3 * cover); const exposure = Math.min(want / r, 11); /* no further: on a moonless night the headlamps are what you see by */
  const mean = lum(ground) * .30, deck = [mean * .92, mean * .97, mean * 1.06] as V3, season = (a: number, b: number, w: number) => Math.max(0, 1 - Math.min(Math.abs(day - a), 365 - Math.abs(day - a)) / w) * b;
  const same = original && kind === 'clear' && (ask.season === 'summer' || (ask.season === 'calendar' && Math.abs(day - 185) < 45));
  return { same, sun, sunEl, moon, moonLit, light: useSun ? sun : moon, color: useSun ? sunColor : moonColor, sunPower, moonPower, sunDisc: [0, 1, 2].map(c => 150000 * T[c] * (1 - cover)) as V3, moonDisc: 7 * (1 - cover), direct: straight, night, cover, deck, wet: rain, rain, wind, exposure, haze: 1 + rain * 2.2 + smooth(8 * RAD, -2 * RAD, sunEl) * (hour < 12 ? .7 : .25), day, green: season(112, 1, 45), gold: season(292, 1, 52), bare: season(15, 1, 75), lamps: Math.max(smooth(4 * RAD, -1 * RAD, sunEl), rain * .8), stars: smooth(-5 * RAD, -14 * RAD, sunEl) * (1 - cover) * (1 - .5 * moonLit * moonUp) };
}
