// Serves the finished build to this machine only. WebGPU needs a real origin, so the files cannot simply be double-clicked.
import path from 'node:path';
const root = path.resolve(import.meta.dir, '../dist'), port = Number(process.env.PORT ?? 4178);
const server = Bun.serve({ hostname: '127.0.0.1', port, async fetch(req) {
  let p: string; try { p = decodeURIComponent(new URL(req.url).pathname); } catch { return new Response('Bad request', { status: 400 }); }
  const f = path.join(root, p.endsWith('/') ? p + 'index.html' : p); if (f !== root && !f.startsWith(root + path.sep)) return new Response('Not found', { status: 404 });
  const file = Bun.file(f); return await file.exists() ? new Response(file, { headers: { 'Cache-Control': 'no-cache' } }) : new Response('Not found', { status: 404 });
} });
console.log(`Tramontane: http://localhost:${server.port}`);
