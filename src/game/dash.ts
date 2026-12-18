/** The printed faces of the two big gauges and the number plate. The needles in front of them are real parts of the car. */
export class Dash {
  readonly art = document.createElement('canvas'); private left = 3;
  constructor() { this.art.width = 1024; this.art.height = 512; this.paint(); void new FontFace('Overpass', 'url(./site/overpass.woff2)', { weight: '100 900' }).load().then(f => { document.fonts.add(f); this.paint(); this.left = 3; }).catch(() => {}); }
  /** True while the picture still needs sending to the graphics card. */
  get fresh() { return this.left > 0 && this.left-- > 0; }
  private paint() {
    const x = this.art.getContext('2d')!, F = (w: number, s: number) => { x.font = `${w} ${s}px Overpass, "Avenir Next", sans-serif`; }; x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 512); x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillStyle = '#e7e6de'; x.fillRect(0, 0, 512, 256); x.strokeStyle = '#c4c3ba'; x.lineWidth = 5; x.strokeRect(9, 9, 494, 238); x.fillStyle = '#1f4a33'; F(700, 50); x.letterSpacing = '5px'; x.fillText('TRAMONTANE', 258, 58); F(800, 142); x.letterSpacing = '4px'; x.fillText('24-70', 258, 168); x.letterSpacing = '0px';
    const face = (cx: number, marks: [number, string][], unit: string, hot: number) => { const at = (k: number, r: number) => { const a = (216 - 16 * k) * Math.PI / 180; return [cx + Math.cos(a) * r, 128 - Math.sin(a) * r]; }; if (hot) { x.strokeStyle = '#c8321a'; x.lineWidth = 9; x.beginPath(); x.arc(cx, 128, 114, -(216 - 16 * hot) * Math.PI / 180, -(216 - 16 * 15) * Math.PI / 180); x.stroke(); } x.fillStyle = '#f1eadb'; F(650, marks.length > 7 ? 26 : 23); for (const [k, t] of marks) { const [a, b] = at(k, 71); x.fillText(t, a, b + 2); } F(550, 17); x.fillStyle = '#b9b09d'; x.fillText(unit, cx, 186); };
    // what is moulded into the tyres' walls, laid out flat: white stands proud of the rubber. Squeezed sideways here because it is wrapped round a long way
    x.save(); x.fillStyle = '#fff'; x.scale(.42, 1); F(800, 92); x.letterSpacing = '14px'; x.fillText('TRAMONTANE', 256 / .42, 322); F(700, 78); x.fillText('245/45 R16  94W', 768 / .42, 322); x.restore(); x.letterSpacing = '0px'; x.textAlign = 'center';
    face(640, [1, 2, 3, 4, 5, 6, 7].map(k => [k * 2, String(k)] as [number, string]), 'rpm x 1000', 13); face(896, [60, 120, 180, 240, 300].map(k => [k / 20, String(k)] as [number, string]), 'km/h', 0);
  }
}
