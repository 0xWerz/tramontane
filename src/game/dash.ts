/** The printed faces of the dials and the number plate. The two big needles in front of them are real parts of the car; the small ones are painted, and painted again when they move. */
const SMALL = ['bar', 'oil °C', 'oil bar', 'water °C', 'volt', 'fuel'], ENDS = [['0', '1.5'], ['50', '150'], ['0', '8'], ['50', '130'], ['8', '16'], ['0', '1']];
export class Dash {
  readonly art = document.createElement('canvas'); private left = 3; private now = [0, .45, 0, .5, .62, 1]; private drawn = this.now.map(() => -1); private wait = 0; private dirty = false;
  constructor(private car = 'z') { this.art.width = 1024; this.art.height = 512; this.paint(); void new FontFace('Overpass', 'url(./site/overpass.woff2)', { weight: '100 900' }).load().then(f => { document.fonts.add(f); this.paint(); this.left = 3; }).catch(() => {}); }
  /** True while the picture still needs sending to the graphics card. */
  get fresh() { return this.left > 0 && this.left-- > 0; } /** True once after the small dials were painted again. */ get moved() { const d = this.dirty; this.dirty = false; return d; }
  /** What the small dials show: the turbo's pressure and the oil's, the water that is left, how far too hot the engine is, and the fuel, all 0 to 1. */
  live(boost: number, oil: number, water: number, hot: number, fuel: number) {
    if (this.car !== 'rally') return; const n = this.now, to = [boost * .8, .45 + hot * .4, .12 + oil * .55, Math.min(1, .5 + (1 - water) * .3 + hot * .5), .62, fuel]; to.forEach((v, i) => n[i] += (v - n[i]) * (i ? .06 : .35)); if (++this.wait < 3 || n.every((v, i) => Math.abs(v - this.drawn[i]) < .006)) return; this.wait = 0; this.small(); this.dirty = true;
  }
  private get ink() { return this.car === 'rally' ? '#ffc23d' : '#f1eadb'; } /** A rally car's figures are yellow. */
  private small() {
    const x = this.art.getContext('2d')!; x.fillStyle = '#000'; x.fillRect(0, 384, 768, 128); x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineCap = 'butt';
    for (let i = 0; i < 6; i++) { // a quarter turn and a bit, from lower left to lower right over the top
      const cx = 64 + i * 128, cy = 448, at = (k: number) => (210 - 240 * k) * Math.PI / 180, ray = (k: number, a: number, b: number) => { const q = at(k); x.beginPath(); x.moveTo(cx + Math.cos(q) * a, cy - Math.sin(q) * a); x.lineTo(cx + Math.cos(q) * b, cy - Math.sin(q) * b); x.stroke(); }; x.strokeStyle = this.ink; for (let k = 0; k <= 8; k++) { x.lineWidth = k % 4 ? 2.5 : 5; ray(k / 8, k % 4 ? 50 : 45, 59); }
      if (i === 1 || i === 3) { x.strokeStyle = '#c8321a'; x.lineWidth = 6; x.beginPath(); x.arc(cx, cy, 56, -at(.82), -at(1)); x.stroke(); } x.fillStyle = this.ink; x.font = '650 19px Overpass, "Avenir Next", sans-serif'; x.fillText(ENDS[i][0], cx - 26, cy + 21); x.fillText(ENDS[i][1], cx + 25, cy + 21); x.font = '550 15px Overpass, "Avenir Next", sans-serif'; x.fillText(SMALL[i], cx, cy + 43);
      x.strokeStyle = '#e8431c'; x.lineWidth = 4.5; ray(this.now[i], -9, 47); x.fillStyle = '#17181a'; x.beginPath(); x.arc(cx, cy, 9, 0, 7); x.fill(); this.drawn[i] = this.now[i];
    }
  }
  private paint() {
    const x = this.art.getContext('2d')!, F = (w: number, s: number) => { x.font = `${w} ${s}px Overpass, "Avenir Next", sans-serif`; }, rally = this.car === 'rally'; x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 512); x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillStyle = '#e7e6de'; x.fillRect(0, 0, 512, 256); x.strokeStyle = '#c4c3ba'; x.lineWidth = 5; x.strokeRect(9, 9, 494, 238); x.fillStyle = '#1f4a33'; F(700, 50); x.letterSpacing = '5px'; x.fillText('TRAMONTANE', 258, 58); F(800, this.car === 'mistral' ? 84 : 142); x.letterSpacing = this.car === 'mistral' ? '1px' : '4px'; x.fillText(this.car === 'mistral' ? 'MI 326 AL' : rally ? '84-92' : '24-70', 258, 168); x.letterSpacing = '0px';
    const face = (cx: number, marks: [number, string][], unit: string, hot: number) => { const at = (k: number, r: number) => { const a = (216 - 16 * k) * Math.PI / 180; return [cx + Math.cos(a) * r, 128 - Math.sin(a) * r]; }; if (rally) { x.strokeStyle = this.ink; for (let k = 0; k <= 15; k++) { x.lineWidth = marks.some(q => q[0] === k) || !k ? 6 : 3; const [a, b] = at(k, x.lineWidth > 4 ? 97 : 104), [c, d] = at(k, 118); x.beginPath(); x.moveTo(a, b); x.lineTo(c, d); x.stroke(); } } if (hot) { x.strokeStyle = '#c8321a'; x.lineWidth = 9; x.beginPath(); x.arc(cx, 128, 114, -(216 - 16 * hot) * Math.PI / 180, -(216 - 16 * 15) * Math.PI / 180); x.stroke(); } x.fillStyle = this.ink; F(650, marks.length > 7 ? 26 : 23); for (const [k, t] of marks) { const [a, b] = at(k, rally ? 78 : 71); x.fillText(t, a, b + 2); } F(550, 17); x.fillStyle = rally ? this.ink : '#b9b09d'; x.fillText(unit, cx, 186); };
    // what is moulded into the tyres' walls, laid out flat: white stands proud of the rubber. Squeezed sideways here because it is wrapped round a long way
    x.save(); x.fillStyle = '#fff'; x.scale(.42, 1); F(800, 92); x.letterSpacing = '14px'; x.fillText('TRAMONTANE', 256 / .42, 322); F(700, 78); x.fillText(rally ? '205/50 R15  86V' : '245/45 R16  94W', 768 / .42, 322); x.restore(); x.letterSpacing = '0px'; x.textAlign = 'center';
    if (this.car === 's15') face(640, [1, 2, 3, 4, 5, 6, 7, 8, 9].map(k => [k / .6, String(k)] as [number, string]), 'rpm x 1000', 14.2); else face(640, [1, 2, 3, 4, 5, 6, 7].map(k => [k * 2, String(k)] as [number, string]), 'rpm x 1000', rally ? 14 : 13); face(896, [60, 120, 180, 240, 300].map(k => [k / 20, String(k)] as [number, string]), 'km/h', 0); if (rally) this.small();
  }
}
