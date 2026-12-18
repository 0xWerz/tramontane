/** The dial in the corner: revs sweep round the outside, nitro sits under them, speed and gear are in the middle. The numbers are page text, so they stay crisp. */
const A0 = Math.PI * .75, SWEEP = Math.PI * 1.5, RED = 6500, TOP = 7500;
export class Hud {
  private c = document.querySelector<HTMLCanvasElement>('#dial')!; private x = this.c.getContext('2d')!; private k = 0; private shown = 0; private glow = 0;
  draw(rpm: number, fuel: number, nitro: number) {
    const k = Math.min(devicePixelRatio, 2), S = 230; if (k !== this.k) { this.k = k; this.c.width = this.c.height = S * k; } const x = this.x, m = S / 2, R = 98; this.shown += (Math.min(rpm, TOP) - this.shown) * .5; this.glow += ((nitro > .1 ? 1 : 0) - this.glow) * .2; const at = (r: number) => A0 + SWEEP * r / TOP, arc = (r: number, a: number, b: number, w: number, s: string) => { x.lineWidth = w; x.strokeStyle = s; x.beginPath(); x.arc(m, m, r, a, b); x.stroke(); };
    x.setTransform(k, 0, 0, k, 0, 0); x.clearRect(0, 0, S, S); x.lineCap = 'butt'; arc(R, at(0), at(RED), 7, '#0e120c66'); arc(R, at(RED), at(TOP), 7, '#c8321a66'); const hot = this.shown > RED; arc(R, at(0), at(this.shown), 7, hot ? '#ff6a3c' : '#f3efe4');
    for (let r = 0; r <= 7000; r += 1000) { const a = at(r), c = Math.cos(a), s = Math.sin(a); x.lineWidth = 2; x.strokeStyle = r >= RED ? '#ff8a66' : '#f3efe4cc'; x.beginPath(); x.moveTo(m + c * (R - 9), m + s * (R - 9)); x.lineTo(m + c * (R - 15), m + s * (R - 15)); x.stroke(); x.fillStyle = r >= RED ? '#ff8a66' : '#f3efe4b0'; x.font = '600 12px Overpass, "Avenir Next", sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(String(r / 1000), m + c * (R - 25), m + s * (R - 25) + 1); }
    const n = this.glow; arc(R + 9, at(0), at(TOP), 3, '#0e120c55'); if (fuel > .004) { if (n > .02) { x.shadowColor = '#6cc0ff'; x.shadowBlur = 14 * n * k; } arc(R + 9, at(0), at(TOP * fuel), 3 + n * 1.5, n > .3 ? '#a9dcff' : '#8fb7cfcc'); x.shadowBlur = 0; } // nitro
  }
}
