/** How many people are playing right now, at the top left. The line to the valley stays open and all but silent: it only speaks when somebody comes or goes. */
export class Crowd {
  private el = document.createElement('div'); private ws: WebSocket | null = null; private tries = 0; private beat = 0; /** People playing, you included. 0 while not known. */ n = 0;
  constructor() {
    this.el.id = 'crowd'; this.el.setAttribute('role', 'status'); document.body.append(this.el);
    if (new URLSearchParams(location.search).has('film') || new URLSearchParams(location.search).has('hud0')) this.el.style.display = 'none';
    if (navigator.webdriver && !new URLSearchParams(location.search).has('crowd')) return; /* the automatic checks are nobody */
    this.open(); addEventListener('pagehide', () => { const w = this.ws; this.ws = null; w?.close(); }); addEventListener('pageshow', e => { if (e.persisted) this.open(); });
  }
  private show(n: number) { this.n = n; this.el.textContent = n ? `${n.toLocaleString()} online` : ''; this.el.title = n > 1 ? `${n} people are playing right now, you included` : n ? 'Only you are playing right now' : ''; }
  private open() {
    const w = this.ws = new WebSocket(`${relay()}/valley`);
    w.onopen = () => { this.tries = 0; clearInterval(this.beat); this.beat = window.setInterval(() => { if (w.readyState === 1) w.send('here'); }, 30000); };
    w.onmessage = e => { if (w !== this.ws || e.data === 'ok') return; try { const q = JSON.parse(e.data); if (q.t === 'online' && q.n > 0) this.show(q.n); } catch { /* not for us */ } };
    w.onclose = () => { if (w !== this.ws) return; clearInterval(this.beat); this.show(0); setTimeout(() => { if (w === this.ws) this.open(); }, Math.min(60000, 2000 * 2 ** this.tries++)); };
  }
}
/** Where the relay is. The copy on your own computer uses the real one, so that it can play with everybody else. */
export const relay = () => location.port === '4178' && /^(localhost|127)/.test(location.hostname) ? 'wss://tramontane.werz.xyz' : location.origin.replace(/^http/, 'ws');
