/// <reference path="./types.d.ts" />
// Serves the game, and passes messages between the two people in a race. Nothing is stored: a room exists only while somebody is in it.
import { DurableObject } from 'cloudflare:workers';
interface Env { ASSETS: { fetch(r: Request): Promise<Response> }; RACE: DurableObjectNamespace<Race> }
const HOSTS = new Set(['tramontane.werz.xyz', 'localhost', '127.0.0.1']), LEAD = 4500;
export class Race extends DurableObject<Env> {
  private last = 0;
  private others(me: WebSocket) { return this.ctx.getWebSockets().filter(s => s !== me && s.readyState === 1); }
  async fetch() {
    const pair = new WebSocketPair(), [mine, theirs] = [pair[0], pair[1]], here = this.ctx.getWebSockets().filter(s => s.readyState === 1), taken = here.map(s => (s.deserializeAttachment() as { seat: number } | null)?.seat);
    if (here.length >= 2) { theirs.accept(); theirs.send('{"t":"full"}'); theirs.close(4000, 'full'); return new Response(null, { status: 101, webSocket: mine }); }
    const seat = taken.includes(0) ? 1 : 0; this.ctx.acceptWebSocket(theirs); theirs.serializeAttachment({ seat }); theirs.send(JSON.stringify({ t: 'seat', seat, friend: here.length === 1 })); for (const s of here) s.send('{"t":"join"}'); return new Response(null, { status: 101, webSocket: mine });
  }
  webSocketMessage(me: WebSocket, m: string | ArrayBuffer) {
    if (typeof m !== 'string') { if (m.byteLength <= 256) for (const s of this.others(me)) s.send(m); return; } if (m.length > 300) return; let q: { t?: string; c?: number }; try { q = JSON.parse(m); } catch { return; }
    if (q.t === 'ping') { me.send(JSON.stringify({ t: 'pong', c: q.c, now: Date.now() })); return; }
    if (q.t === 'start') { const now = Date.now(); if (now - this.last < LEAD + 1000 || !this.others(me).length) return; this.last = now; const go = JSON.stringify({ t: 'go', at: now + LEAD }); for (const s of this.ctx.getWebSockets()) if (s.readyState === 1) s.send(go); return; }
    for (const s of this.others(me)) s.send(m);
  }
  webSocketClose(me: WebSocket) { for (const s of this.others(me)) s.send('{"t":"left"}'); try { me.close(); } catch { /* already gone */ } }
  webSocketError(me: WebSocket) { this.webSocketClose(me); }
}
export default { async fetch(req: Request, env: Env): Promise<Response> {
  const m = new URL(req.url).pathname.match(/^\/race\/([a-z0-9]{5,16})$/); if (!m) return env.ASSETS.fetch(req); if (req.headers.get('Upgrade') !== 'websocket') return new Response('This address is for the game itself', { status: 426 });
  let from = ''; try { from = new URL(req.headers.get('Origin') ?? '').hostname; } catch { /* none given */ } if (!HOSTS.has(from)) return new Response('Not from here', { status: 403 }); return env.RACE.get(env.RACE.idFromName(m[1])).fetch(req);
} };
