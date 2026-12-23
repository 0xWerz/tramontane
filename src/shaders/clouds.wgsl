// Clouds as solid things in the air. They are marched through on the graphics chip a small piece at a time, into a picture of the whole sky that is finished every few seconds; between two such pictures
// the clouds glide with the wind and the one melts into the next. After Schneider, "The Real-Time Volumetric Cloudscapes of Horizon Zero Dawn" (2015), with light scattered many times approximated as in Wrenninge et al., "Oz: The Great and Volumetric" (2013).
// All lengths here are kilometres. The map: azimuth across, height above the horizon up, with most rows spent low in the sky, where a driver looks.
struct CloudU { at: vec4f, dir: vec4f, light: vec4f, ground: vec4f, kind: vec4f, slab: vec4f, area: vec4f, size: vec4f };
// at: the camera (xz) in the drifting cloud field, slow change of shape, and the camera's place over the ground for clouds that stand still (packed in slab.zw) | dir: towards the sun or moon | light: its light at cloud height | ground: light coming up off the land
// kind: how much cumulus, how much of the tramontane's wave cloud, how much high ice cloud, how thick | slab: lowest and highest cumulus, camera over the ground | area: corner and size of the piece being drawn | size: of the map, width of the shadow picture in km
@group(0) @binding(0) var<uniform> U: CloudU;
@group(0) @binding(1) var base: texture_3d<f32>;
@group(0) @binding(2) var fine: texture_3d<f32>;
@group(0) @binding(3) var smp: sampler;
@group(0) @binding(4) var lut: texture_2d<f32>;
@group(0) @binding(5) var dst: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var dstS: texture_storage_2d<rgba8unorm, write>;
const PI = 3.14159265; const RE = 6360.; const WIND = vec2f(.8645, .5026);
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
fn remap(x: f32, a: f32, b: f32) -> f32 { return (x - a) / max(b - a, 1e-4); }
fn n3(p: vec3f) -> vec4f { return textureSampleLevel(base, smp, p, 0.); }
fn h22(p: vec2f) -> vec4f { var v = vec3u(vec3i(vec3f(p, 7.)) + 4096) * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v = v ^ (v >> vec3u(16u)); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec4f(vec3f(v), f32(v.x ^ v.y)) / 4294967295.; }
/// Where cumulus gathers, and how tall it grows there: fields of cloud some twenty kilometres across, broken into heaps of one or two.
fn weather(p: vec2f) -> vec2f { let a = n3(vec3f(p / 31., .37)).r; let b = n3(vec3f(p / 11.5 + .3, .71)).r; let c = n3(vec3f(p / 6.3 + .6, .13)).g; let m = a * .40 + b * .42 + c * .30; let k = smoothstep(.70 - .42 * U.kind.x, .98 - .42 * U.kind.x, m); let broad = smoothstep(.36, .66, a * .48 + b * .52); return vec2f(k * mix(.72, 1., broad), mix(.09, .90, k) * mix(.55, 1., c) * mix(.40, 1., broad)); /* a small cloud by itself is a low flat tuft: only where the air rises over a wide stretch of land do they tower */ /* steep at its rim and level in the middle, so a heap has shoulders and not a point */ }
fn cumulus(p: vec3f, whole: bool) -> f32 {
  let h0 = (p.y - U.slab.x) / (U.slab.y - U.slab.x); if (h0 <= 0. || h0 >= 1.) { return 0.; } let w = weather(p.xz); if (w.x <= .01) { return 0.; } let h = h0 / w.y; if (h >= 1.) { return 0.; }
  let q = p + vec3f(WIND.x, 0., WIND.y) * h0 * .35; let s = n3(vec3f(q.xz, q.y * 1.15 + U.at.z).xzy / 5.2); let f = dot(s.gba, vec3f(.625, .25, .125));
  let body = sat(remap(s.r, f - 1., 1.)) * smoothstep(0., .07, h) * sqrt(max(1. - pow(sat((h - .12) / .88), 2.6), 0.)); /* flat underneath, where rising air reaches its dew point, and heaped above */ var d = sat(remap(body, 1. - w.x * .92, 1.)) * mix(.45, 1., h);
  if (!whole || d <= 0.) { return d; } let e = textureSampleLevel(fine, smp, vec3f(q.x, q.y + U.at.z * 3., q.z) / .58, 0.).r; let e2 = textureSampleLevel(fine, smp, q / .19, 0.).g; return sat(remap(d, mix(mix(e, 1. - e, sat(h * 5.)) * .34 + e2 * .10, 0., d * .55), 1.)) * 1.25;
}
/// The tramontane's own cloud. Wind that has been lifted over the mountains goes on rising and falling in long waves downwind, and at each crest stands a smooth almond of cloud. The wind blows through it; the cloud itself does not move.
fn wave(p: vec3f) -> f32 {
  let g = p.xz + U.slab.zw - U.at.xy; let a = dot(g, WIND); let c = dot(g, vec2f(-WIND.y, WIND.x)); let cell = vec2f(11., 17.); let i = floor(vec2f(a, c) / cell); var d = 0.;
  for (var x = -1; x <= 1; x++) { for (var y = -1; y <= 1; y++) {
    let k = i + vec2f(f32(x), f32(y)); let r = h22(k); let r2 = h22(k + 91.); if (r.x > .16 + .34 * U.kind.y) { continue; } let o = vec2f(a, c) - (k + .5 + (r.yz - .5) * vec2f(.5, .7)) * cell; let ra = mix(.9, 2.1, r2.x); let rc = mix(2.4, 6.0, r2.y); let u = vec2f((o.x + o.y * o.y * .012) / ra, o.y / rc); let e = dot(u, u); if (e >= 1.) { continue; }
    let plates = 1. + floor(r2.z * 3.4); let thick = mix(.20, .40, r.w); let alt = 3.7 + 1.4 * r2.w; let grain = n3(vec3f(a / 3.4, p.y * .9, c / 7.)).g; let wisp = n3(vec3f(a / 9., p.y * 2.2, c / 3.)).b;
    for (var n = 0.; n < plates; n += 1.) { let s = 1. - n * (.10 + .06 * r.y); let v = u + vec2f(.05, .03) * n * (r.z - .5) * 3.; let e2 = dot(v, v) / (s * s); if (e2 >= 1.) { continue; } let t = thick * s * pow(1. - e2, .72) + .015; let yy = p.y - alt - n * thick * .80 - .07 * sin(u.x * 2.2 + r.y * 6.) - .05 * sin(u.y * 3.1 + r.z * 6.); let q = abs(yy * select(1.7, 1., yy > 0.)) / t; let lee = smoothstep(-.1, 1., u.x);
      d = max(d, smoothstep(1., .38, q + .55 * wisp * lee + .10 * grain) * smoothstep(1., .55, e2 + .25 * wisp * lee) * (.55 + .45 * grain)); } } }
  return d;
}
/// A storm on its way: how far, in kilometres, a spot lies behind the storm's front edge (below zero: still ahead of it) and ahead of its back edge. U.at.w: how much of a storm there is; U.dir.w and U.light.w: where its front and its back stand over the valley, along the wind.
fn storm(p: vec3f) -> vec2f { let g = p.xz + U.slab.zw - U.at.xy; let a = dot(g, WIND); let c = dot(g, vec2f(-WIND.y, WIND.x)); let bow = (n3(vec3f(c / 26., .3, .62)).r - .5) * 5. + (n3(vec3f(c / 7.3, a / 19., .27)).r - .5) * 1.6; return vec2f(U.dir.w + bow - a, a - U.light.w + bow); }
/// The storm cloud: a low dark shelf along its front, towers nine kilometres high behind that, and far ahead of it, high up, the flat sheet of ice that the towers push out. It is a solid body with a billowing skin.
fn tower(p: vec3f, whole: bool) -> f32 {
  let q = storm(p); let x = min(q.x, q.y); var d = 0.;
  if (x > -1.2) { let c = n3(vec3f(p.x / 17., p.z / 17., .81)).r; let base = mix(.60, 1.02, smoothstep(.2, 2.6, x)) + (n3(vec3f(p.x / 3.4, p.z / 3.4, .35 + U.at.z * 2.)).r - .5) * .40; let high = mix(1.9, 9.6, smoothstep(.3, 4.6, x + (c - .5) * 5.));
    let lean = x - 1.3 * smoothstep(1.3, 3.2, p.y) * smoothstep(9., 6., p.y); let skin = min(min(lean, (high - p.y) * .8), (p.y - base) * 3.); if (skin > -1.2) {
      let s = n3(vec3f(p.x, p.y + U.at.z, p.z).xzy / 7.7); var e = skin + (dot(s.gba, vec3f(.60, .27, .13)) - .60) * mix(.55, 3.1, smoothstep(base + .1, base + 1.3, p.y)); if (whole && e > -.12 && e < .7) { let a = textureSampleLevel(fine, smp, vec3f(p.x, p.y + U.at.z * 3., p.z) / 1.10, 0.).r; let b = textureSampleLevel(fine, smp, p / .31, 0.).g; e += (a - .55) * .34 + (b - .5) * .09; } d = smoothstep(0., .20, e) * .62 * mix(.45, 1., smoothstep(0., .8, e)); } }
  if (p.y > 8.5 && p.y < 10.) { let ahead = smoothstep(-17., -1., x) * step(-2., q.y); if (ahead > 0.) { let n = n3(vec3f(p.x / 23., p.z / 9., .5)).r; let m = n3(vec3f(p.x / 4.1, p.z / 4.1, .2)).g; d = max(d, ahead * ahead * smoothstep(8.5 + .7 * (1. - ahead), 9.3, p.y) * smoothstep(10., 9.5, p.y) * smoothstep(.22, .70, n * .8 + m * .25 + ahead * .32) * .022); } }
  return d * U.at.w;
}
/// How many kilometres of it lie over a spot: what makes its belly so dark.
fn over(p: vec3f) -> f32 { let q = storm(p); let x = min(q.x, q.y); return U.at.w * max(mix(1.9, 9.6, smoothstep(.3, 4.6, x)) - p.y, 0.) * smoothstep(-.2, .9, x); }
/// Rain hanging under it, per kilometre: grey curtains slanting back from the way the storm moves.
fn curtain(p: vec3f) -> f32 { let q = storm(vec3f(p.x + WIND.x * (1. - p.y) * .35, p.y, p.z + WIND.y * (1. - p.y) * .35)); let x = min(q.x, q.y); if (x < .25) { return 0.; } let g = p.xz + U.slab.zw - U.at.xy; let c = dot(g, vec2f(-WIND.y, WIND.x)) + dot(g, WIND) * .2; let n = n3(vec3f(c / 5.2, .4, dot(g, WIND) / 11.)).r * .6 + n3(vec3f(c / 1.7, .2, dot(g, WIND) / 7.)).r * .4; return U.at.w * smoothstep(.25, 1.3, x) * (.06 + 1.15 * smoothstep(.30, .72, n)); }
fn density(p: vec3f, whole: bool) -> f32 { var d = 0.; if (U.at.w > .01) { d = tower(p, whole) / max(U.kind.w, .01); } if (U.kind.x > .01) { d = max(d, cumulus(p, whole)); } if (U.kind.y > .01 && p.y > 3.0 && p.y < 7.2) { d = max(d, wave(p) * .20); } return d * U.kind.w; }
fn hg(c: f32, g: f32) -> f32 { return (1. - g * g) / (4. * PI * pow(max(1. + g * g - 2. * g * c, 1e-4), 1.5)); }
/// Light arriving at a point inside, having come through this much cloud: straight on, and scattered on the way two, three, four times, each time losing its direction and finding an easier way through.
fn lit(od: f32, mu: f32) -> f32 { var s = 0.; var a = 1.; var b = 1.; var g = 1.; for (var i = 0; i < 4; i++) { s += a * exp(-od * b) * mix(mix(hg(mu, .80 * g), hg(mu, -.28 * g), .32), hg(mu, .95 * g), .06); a *= .56; b *= .42; g *= .55; } return s; }
fn lutUv(d: vec3f) -> vec2f { let el = asin(clamp(d.y, -1., 1.)); let c = sign(el) * sqrt(abs(el) / (PI / 2.)); return vec2f(fract(atan2(d.z, d.x) / (2. * PI) + 1.), clamp((1. - c) * .5, .004, .996)); }
fn skyL(d: vec3f) -> vec3f { return textureSampleLevel(lut, smp, lutUv(d), 0.).rgb; }
/// How far along a ray lies a layer at this height, on a round Earth.
fn reach(s: f32, H: f32) -> f32 { return 2. * H / (s + sqrt(s * s + 2. * H * (1. - s * s) / RE)); }
fn altOf(t: f32, s: f32) -> f32 { return t * s + t * t * (1. - s * s) / (2. * RE); }
/// How much light the air lets through over this distance: haze, which lies low, and the air itself.
fn airT(t: f32, s: f32) -> vec3f { let h = max(altOf(t, s), .001); let m = 1.2 * (1. - exp(-h / 1.2)) / h * t; let r = 8. * (1. - exp(-h / 8.)) / h * t; return exp(-vec3f(.0436, .0525, .0665) * m - vec3f(.0058, .0135, .0331) * r); }
fn still(p: vec2f) -> f32 { return fract(52.9829189 * fract(dot(p, vec2f(.06711056, .00583715)))); }
@compute @workgroup_size(8, 8) fn draw(@builtin(global_invocation_id) id: vec3u) {
  let at = vec2f(id.xy) + U.area.xy; if (any(vec2f(id.xy) >= U.area.zw)) { return; } let uv = (at + .5) / U.size.xy; let el = pow(uv.y, 1.6) * PI / 2.; let az = uv.x * 2. * PI; let d = vec3f(cos(el) * cos(az), sin(el), cos(el) * sin(az)); let s = d.y; let mu = dot(d, U.dir.xyz);
  let up = (skyL(vec3f(0., 1., 0.)) * 2. + skyL(vec3f(.8, .6, 0.)) + skyL(vec3f(-.8, .6, 0.)) + skyL(vec3f(0., .6, .8)) + skyL(vec3f(0., .6, -.8))) / 6.; let clear = skyL(d);
  var L = vec3f(0.); var T = 1.; var far = 0.; var seen = 0.; let waves = U.kind.y > .01; let lo = select(U.slab.x, min(U.slab.x, 3.1), waves); let big = U.at.w > .01; let bottom = select(select(lo, 3.1, U.kind.x <= .01), .55, big); let top = select(select(U.slab.y, 7.0, waves), 10., big);
  let t0 = reach(s, bottom); let t1 = min(reach(s, top), t0 + select(26., 46., big)); if (t0 < 95. && (U.kind.x > .01 || waves || big)) {
    let N = select(1., 1.2, big) * mix(150., 64., smoothstep(.05, .6, s)); let dt = (t1 - t0) / N; var t = t0 + dt * still(at); var idle = 0; var creep = 0;
    for (var i = 0; i < select(190, 300, big) && t < t1; i++) {
      let p = vec3f(d.x * t + U.at.x, altOf(t, s), d.z * t + U.at.y); let look = density(p, false); let ds = select(dt, dt * .16, creep > 0); if (look <= 0.) { if (creep > 0) { creep--; } t += ds * select(1., 2., idle > 3 && !big); idle++; continue; } if (big && creep == 0) { t -= dt * .84; creep = 8; idle = 0; continue; } /* its skin is sharp: step back and come up to it slowly */ if (!big && idle > 3) { t -= ds; idle = 0; continue; } idle = 0; creep = select(0, 8, big);
      let den = density(p, true); if (den > .001) {
        var od = 0.; var last = 0.; for (var k = 0; k < 6; k++) { let e = array<f32, 6>(.035, .10, .22, .42, .80, 1.6)[k]; od += density(p + U.dir.xyz * (e + last) * .5, k < 2) * (e - last); last = e; } let h = sat((p.y - bottom) / (top - bottom)); let sg = den * 62.;
        let powder = mix(1., 1. - exp(-sg * .10 - od * 40.), .35 * sat(.5 - mu * .5)); /* the thin edge facing you has had little chance to scatter light back */ let amb = mix(U.ground.rgb * .75, up, .30 + .70 * h) * mix(.42, 1., exp(-od * 14.)) * .92 * select(1., .055 + .80 * exp(-over(p) * .70), big);
        let S = U.light.rgb * lit(od * 62., mu) * powder * 1.5 + amb; let tr = exp(-sg * ds); L += T * S * (1. - tr); let w = T * (1. - tr); far += w * t; seen += w; T *= tr; if (T < .006) { T = 0.; break; }
      }
      t += ds;
    }
  }
  let Tend = airT(260., s); if (seen > .0001) { let q = airT(far / seen, s); L = L * q + clear * seen * select(1., .24, big) * min((1. - q) / max(1. - Tend, vec3f(.02)), vec3f(1.)); }
  // ice cloud nine kilometres up: combed out into threads by the wind there
  if (U.kind.z > .01) { let tc = reach(s, 9.2); let g = d.xz * tc + U.at.xy * .45; let a = dot(g, normalize(vec2f(.94, .34))); let c = dot(g, normalize(vec2f(-.34, .94))); let bend = n3(vec3f(a / 90., c / 70., .55)).r * 9.; let big = n3(vec3f(a / 130., (c + bend) / 61., .21)).r; let hair = n3(vec3f(a / 52., (c + bend) / 9., .83)).r * .6 + n3(vec3f(a / 21., (c + bend) / 3.1, .47)).r * .4; let den = smoothstep(.70 - .30 * U.kind.z, 1.05 - .22 * U.kind.z, big * .55 + hair * .50) * .42; let tr = exp(-den / max(s, .12)); let q = airT(tc, s); let S = U.light.rgb * (hg(mu, .75) * .55 + hg(mu, .1) * .45) * 1.3 + up * .55; let l = S * (1. - tr) * q + clear * (1. - tr) * min((1. - q) / max(1. - Tend, vec3f(.02)), vec3f(1.)); L += T * l; T *= tr; }
  if (U.at.w > .01) { /* the rain, which stands in front of the cloud it falls from */ let te = min(reach(s, .95), 30.); var od = 0.; var near = 0.; for (var i = 0; i < 20; i++) { let a = f32(i) / 20.; let b = f32(i + 1) / 20.; let t = te * mix(a * a, b * b, still(at)); let r = curtain(vec3f(d.x * t + U.at.x, altOf(t, s), d.z * t + U.at.y)) * te * (b * b - a * a); od += r; near += r * t; } if (od > .001) { let tr = exp(-od); let q = airT(near / od, s); let S = (up * .085 + clear * .025 + U.ground.rgb * .10) * q + clear * .16 * min((1. - q) / max(1. - Tend, vec3f(.02)), vec3f(1.)); L = S * (1. - tr) + L * tr; T *= tr; } }
  let edge = smoothstep(.006, .035, s); textureStore(dst, vec2u(at), vec4f(L * edge, mix(1., T, edge)));
}
/// Their shadow: for every spot of ground, how much of the light finds its way down through the clouds that stand between.
@compute @workgroup_size(8, 8) fn shade(@builtin(global_invocation_id) id: vec3u) {
  let at = vec2f(id.xy) + U.area.xy; if (any(vec2f(id.xy) >= U.area.zw)) { return; } let g = ((at + .5) / U.size.w - .5) * U.size.z; let l = vec3f(U.dir.x, max(U.dir.y, .10), U.dir.z); let waves = U.kind.y > .01; let lo = select(select(U.slab.x, 3.1, waves && U.kind.x <= .01), .6, U.at.w > .01); let hi = select(select(U.slab.y, 7., waves), 9., U.at.w > .01); var od = 0.; let n = 36; let st = (hi - lo) / f32(n);
  for (var i = 0; i < n; i++) { let h = lo + (f32(i) + still(at)) * st; let p = vec3f(g.x - U.slab.z + U.at.x + l.x / l.y * h, h, g.y - U.slab.w + U.at.y + l.z / l.y * h); od += density(p, false) * st / l.y; }
  textureStore(dstS, vec2u(at), vec4f(select(.10, .015, U.at.w > .5 && od > 1.2) + .90 * exp(-od * 30.), 0., 0., 1.));
}
// The two blocks of noise clouds are carved from, made once when the game starts. Each repeats without a seam.
@group(0) @binding(0) var dst3: texture_storage_3d<rgba8unorm, write>;
fn h33(p: vec3f, n: f32) -> vec3f { var v = vec3u(vec3i(p + n) % vec3i(i32(n))) * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v = v ^ (v >> vec3u(16u)); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec3f(v) / 4294967295.; }
fn worley(p: vec3f, n: f32) -> f32 { let q = p * n; let i = floor(q); let f = q - i; var d = 1.; for (var x = -1; x <= 1; x++) { for (var y = -1; y <= 1; y++) { for (var z = -1; z <= 1; z++) { let o = vec3f(vec3i(x, y, z)); let r = o + h33(i + o, n) - f; d = min(d, dot(r, r)); } } } return 1. - sqrt(d); }
fn grad(p: vec3f, n: f32) -> f32 { let q = p * n; let i = floor(q); let f = q - i; let u = f * f * f * (f * (f * 6. - 15.) + 10.); var v: array<f32, 8>; for (var k = 0; k < 8; k++) { let o = vec3f(f32(k & 1), f32((k >> 1) & 1), f32(k >> 2)); v[k] = dot(h33(i + o, n) * 2. - 1., f - o); } return mix(mix(mix(v[0], v[1], u.x), mix(v[2], v[3], u.x), u.y), mix(mix(v[4], v[5], u.x), mix(v[6], v[7], u.x), u.y), u.z); }
fn heaps(p: vec3f, n: f32) -> f32 { return worley(p, n) * .625 + worley(p, n * 2.) * .25 + worley(p, n * 4.) * .125; }
@compute @workgroup_size(4, 4, 4) fn bake(@builtin(global_invocation_id) id: vec3u) { let p = (vec3f(id) + .5) / 128.; let g = clamp((grad(p, 4.) + grad(p, 8.) * .5 + grad(p, 16.) * .25 + grad(p, 32.) * .125) * .62 + .5, 0., 1.); let w = heaps(p, 4.); textureStore(dst3, id, vec4f(clamp(remap(mix(1., g, .62), 1. - w, 1.), 0., 1.), heaps(p, 6.), heaps(p, 12.), heaps(p, 20.))); }
@compute @workgroup_size(4, 4, 4) fn bakeFine(@builtin(global_invocation_id) id: vec3u) { let p = (vec3f(id) + .5) / 48.; textureStore(dst3, id, vec4f(heaps(p, 3.), heaps(p, 5.), 0., 1.)); }
