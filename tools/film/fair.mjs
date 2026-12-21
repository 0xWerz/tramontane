// Shared by the scripts here that time the graphics chip or compare pictures. One browser with one page is alive at any moment: each version is opened, measured and closed before the next, because memory on this machine is short and macOS pauses programs when it runs out.
import { execFileSync } from 'node:child_process'; import { open } from './rig.mjs';
const sh = (c, ...x) => execFileSync(c, x, { maxBuffer: 1 << 28 }).toString(), swap = () => +(sh('sysctl', '-n', 'vm.swapusage').match(/used = ([\d.]+)M/)?.[1] ?? 0), s0 = swap(); let beat = Date.now(), gap = 0, now = null;
setInterval(() => { const t = Date.now(); gap = Math.max(gap, t - beat - 250); beat = t; }, 250).unref(); // a pause shows as a hole in this beat
setTimeout(async () => { console.log('VOID: nearly three minutes are up, stopping so the others get their turn'); await now?.b.close().catch(() => {}); process.exit(1); }, 170000).unref();
/** Opens one build, runs `f` with its page, and closes the whole browser again. */
export async function visit(dir, w, h, at, f) { if (now) throw new Error('one at a time'); process.env.DIST = dir; now = await open(w, h, 1, at, dir); try { return await f(now.p, gpuOf()); } finally { const b = now.b; now = null; await b.close(); } }
const gpuOf = () => { const p = sh('ps', '-Ao', 'pid=,ppid=,command=').split('\n').map(l => l.match(/^\s*(\d+)\s+(\d+)\s+(.*)$/)).filter(Boolean).map(m => ({ pid: +m[1], up: +m[2], cmd: m[3] })), kids = new Set([process.pid]); for (let k = 0; k < 4; k++) for (const q of p) if (kids.has(q.up)) kids.add(q.pid); return p.find(q => kids.has(q.pid) && q.cmd.includes('--type=gpu-process'))?.pid; };
/** Milliseconds the chip has spent on one browser so far, as macOS counts it. */
export const used = pid => { let t = 0; for (const b of sh('ioreg', '-r', '-c', 'AGXDeviceUserClient', '-l', '-w0').split('+-o ')) if (b.includes(`"IOUserClientCreator" = "pid ${pid},`)) for (const g of b.matchAll(/"accumulatedGPUTime"=(\d+)/g)) t += +g[1]; return t / 1e6; };
/** Says whether what was just measured can be believed, and ends the script. The longest single wait on a command counts as no pause below two seconds. */
export const verdict = () => { const s = swap(), bad = gap > 2000 || s - s0 > 64; console.log(`${bad ? 'VOID' : 'valid'}: longest pause ${(gap / 1000).toFixed(1)} s, swap ${s0.toFixed(0)} to ${s.toFixed(0)} MB`); process.exit(bad ? 1 : 0); };
export const mid = v => { const s = [...v].sort((x, y) => x - y); return s.length & 1 ? s[s.length >> 1] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2; };
/** Turns taken by the versions: a b c, c b a, a b c … so a slow drift touches all of them alike. */
export const turns = (n, legs) => Array.from({ length: legs }, (_, k) => Array.from({ length: n }, (_, i) => k % 2 ? n - 1 - i : i)).flat();
