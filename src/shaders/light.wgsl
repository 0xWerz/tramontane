@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var gA: texture_2d<f32>;
@group(0) @binding(3) var gN: texture_2d<f32>;
@group(0) @binding(4) var aoT: texture_2d<f32>;
@group(0) @binding(5) var fogT: texture_2d<f32>;
@group(0) @binding(6) var shadowMap: texture_depth_2d_array;
@group(0) @binding(7) var shadowCmp: sampler_comparison;
@group(0) @binding(8) var sky: texture_2d<f32>;
@group(0) @binding(9) var env: texture_2d<f32>;
@group(0) @binding(10) var hist: texture_2d<f32>;
@group(0) @binding(11) var envS: sampler;
@group(0) @binding(12) var linS: sampler;
@group(0) @binding(13) var cube: texture_cube<f32>;
@group(0) @binding(14) var under: texture_2d<f32>;
@group(0) @binding(15) var farMap: texture_depth_2d;
@group(0) @binding(16) var horizon: texture_2d<f32>;
@group(0) @binding(17) var clouds: texture_2d_array<f32>;
/// The clouds in one direction: the light they send, and how much of the sky behind them still shows. Two pictures of them, each slid along by the wind since it was drawn.
fn cloudUv(d: vec3f, off: vec2f) -> vec2f { let q = normalize(vec3f(d.x / d.y * F.cl2.y + off.x, F.cl2.y, d.z / d.y * F.cl2.y + off.y)); return vec2f(fract(atan2(q.z, q.x) / (2. * PI) + 1.), clamp(pow(asin(q.y) / (PI / 2.), .625), .0015, .9985)); }
fn cloudsAt(d: vec3f) -> vec4f { if (d.y < .004 || F.cl3.y < .5) { return vec4f(0., 0., 0., 1.); } let b = textureSampleLevel(clouds, envS, cloudUv(d, F.cl0.zw), i32(F.cl2.w), 0.); if (F.cl2.x > .999) { return b; } return mix(textureSampleLevel(clouds, envS, cloudUv(d, F.cl0.xy), i32(F.cl2.z), 0.), b, F.cl2.x); }
/// Lightning: the cloud lit up from inside, and the stroke itself.
fn flash(d: vec3f, cloud: f32) -> vec3f { if (F.bolt.y <= 0.) { return vec3f(0.); } let b = vec2f(cos(F.bolt.x), sin(F.bolt.x)); let q = normalize(d.xz); let side = q.x * b.y - q.y * b.x; let front = dot(q, b); if (front < 0.) { return vec3f(0.); } let up = d.y / max(length(d.xz), .01); let e = vec2f(side / (.08 + F.bolt.z * .85), (up - F.bolt.z * 1.30) / (.04 + F.bolt.z * .75)); let glow = exp(-dot(e, e) * 1.3) * cloud * (.35 + 1.3 * noise3(vec3f(d.x, d.y * 1.6, d.z) * 9. + F.bolt.w)); var o = vec3f(.72, .80, 1.) * glow * F.bolt.y * .42;
  if (up > 0. && up < F.bolt.z) { let k = F.bolt.z; let y = up / k; let s = F.bolt.w; let bend = ((noise3(vec3f(y * 2.3, s, 1.)) - .5) * .50 + (noise3(vec3f(y * 7., s, 2.)) - .5) * .20 + (noise3(vec3f(y * 23., s, 3.)) - .5) * .07 + (noise3(vec3f(y * 61., s, 4.)) - .5) * .03) * k; let px = .0007 + k * .0010; let line = exp(-pow((side - bend) / px, 2.)); let fork = bend + (y - .62) * -.7 * k * (noise3(vec3f(y * 11., s, 5.)) - .15); let twig = exp(-pow((side - fork) / (px * .7), 2.)) * step(y, .62) * step(.22, y) * .35; o += vec3f(.86, .90, 1.) * (line + twig + exp(-abs(side - bend) / (k * .05)) * .035) * F.bolt.y * 26.; } return o; }
/// Sky and clouds together, as a mirror shows them.
fn heaven(d: vec3f) -> vec3f { let s = textureSampleLevel(sky, envS, envUv(d), 0.); if (s.a < .01) { return s.rgb; } let k = cloudsAt(d); return mix(s.rgb, s.rgb * k.a + k.rgb, s.a); }
@group(0) @binding(19) var brief: texture_2d<f32>; // see brief.wgsl
@group(0) @binding(20) var rawS: sampler; // for reading depths as they are
/// The sky photo as the camera sees it. Around the horizon its fine detail comes from a far sharper picture.
fn skyAt(d: vec3f) -> vec4f { let uv = envUv(d); let c0 = textureSampleLevel(sky, envS, uv, 0.); var c = c0.rgb; let y = (uv.y - .40490723) * 8192.; if (y > 1. && y < 1023. && (F.q2.z < .5 || dot(d, vec3f(-.7881, .2236, -.5735)) < .9993)) { let h = uv.x * 2.; let k = textureSampleLevel(horizon, linS, vec2f(fract(h), (y + step(1., h) * 1040.) / 2064.), 0.).r; c *= mix(exp2((k * 2. - 1.) * 1.15), 1., c0.a); } if (F.storm.z > .01 && c0.a < .99) { /* rain between us and the far hills */ let q = normalize(d.xz); let w = vec2f(.8645, .5026); var s = dot(q, w) * 9000.; if (abs(s) < 1.) { s = 1.; } let o = dot(F.cam.xz, w); let t0 = (F.storm.x - 500. - o) / s; let t1 = (F.storm.y + 500. - o) / s; let a = clamp(min(t0, t1), 0., 1.); let b = clamp(max(t0, t1), 0., 1.); let od = .42 * F.storm.z * 9. * (b - a); let k = cloudsAt(normalize(vec3f(q.x, .045, q.y))); c = mix(c, k.rgb, (1. - exp(-od)) * (1. - c0.a) * (1. - k.a)); }
  if (c0.a < .01) { return vec4f(c, 0.); } { let l = lum(c); let blue = smoothstep(.98, 1.6, c.b / max(c.r, 1e-5)); c = max(mix(vec3f(l), c, 1. + .55 * blue), vec3f(0.)) * mix(1., .80, blue); } /* a camera's film and filter hold clear sky deeper than it measures */ let k = cloudsAt(d); return vec4f(mix(c, c * k.a + k.rgb, c0.a) + flash(d, 1. - k.a) * c0.a, c0.a * k.a); }
fn h21s(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
fn h22s(p: vec2f) -> vec2f { var q = fract(vec3f(p.xyx) * vec3f(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
/// Stars, drawn as points a pixel wide whatever the zoom. One star to each square of a fine grid over the sky, its brightness drawn from the real sky's census:
/// each magnitude fainter there are about three times as many (Jensen et al., "A Physically-Based Night Sky Model", 2001), so a handful blaze and most can barely be seen. More of them along the Milky Way.
fn starsAt(d: vec3f) -> vec3f {
  let a = abs(d); let m = max(a.x, max(a.y, a.z)); var q: vec2f; var f = 0.; if (m == a.x) { q = d.yz / a.x; f = select(0., 1., d.x > 0.); } else if (m == a.y) { q = d.xz / a.y; f = select(2., 3., d.y > 0.); } else { q = d.xy / a.z; f = select(4., 5., d.z > 0.); }
  let cell = floor(q * 65.); let h = h22s(cell + f * 71.3); let u = max(h21s(cell * 1.7 + f * 13.1), 2e-5); let sq = (cell + .15 + .7 * h) / 65.; var sd: vec3f; if (m == a.x) { sd = vec3f(sign(d.x), sq); } else if (m == a.y) { sd = vec3f(sq.x, sign(d.y), sq.y); } else { sd = vec3f(sq, sign(d.z)); }
  let px = 2. / (F.proj.y * F.size.y); let band = exp(-pow(dot(d, normalize(vec3f(.42, .35, .84))), 2.) * 14.); let b = min(.0045 * pow(u, -.784) * (1. + 2.2 * band), 14.); let low = smoothstep(0., .3, d.y);
  let tw = 1. + (1. - low * .8) * .3 * sin(F.cam.w * (4. + 9. * h.y) + 40. * h.x); return mix(vec3f(1., .82, .62), vec3f(.72, .84, 1.), h.x * h.x * (3. - 2. * h.x)) * b * tw * low * exp(-(1. - dot(d, normalize(sd))) / (.5 * px * px * .8));
}
/// What the car sees in a direction: the live surroundings, with the sky photo behind them. Rays that head for the road land where they really would.
fn around(R: vec3f, p: vec3f, al: f32) -> vec3f {
  var d = R; if (R.y < -.03) { let t = (p.y - F.probe.w) / -R.y; if (t > 0. && t < 60.) { d = p + R * t - F.probe.xyz; } }
  let q = textureSampleLevel(cube, envS, d, log2(al * 620. + 1.)); if (q.a > .995) { return q.rgb; }
  var s: vec3f; if (al < .003) { s = min(heaven(R), vec3f(60.)); } else { s = textureSampleLevel(env, envS, envUv(R), sqrt(al) * 5.).rgb; } return q.rgb + s * (1. - q.a);
}
/// Car surfaces: baked sky visibility, live reflections, and for the bodywork a metallic base under clear lacquer.
fn shadeCar(p: vec3f, N: vec3f, V: vec3f, alb: vec3f, met: f32, rough: f32, coat: bool, vis: f32, ssao: f32, em: f32, px: vec2f) -> vec3f {
  let L = F.sun.xyz; let nv = max(dot(N, V), 1e-3); let nl = max(dot(N, L), 0.); let f0 = mix(vec3f(.04 * select(mix(1., .38, smoothstep(.42, .78, rough)), 1., coat)), alb, met); /* rubber and grained plastic are full of pits that swallow most of the sheen a smooth surface of the same stuff would have */ let dif = alb * (1. - met); let R = reflect(-V, N); let ao = vis * ssao; var sh = 0.; if (nl > 0.) { sh = shadowAt(p, N, px); } let H = normalize(V + L); let nh = max(dot(N, H), 0.); let vh = max(dot(V, H), 0.); let al = max(rough * rough, .002);
  let amb = mix(textureSampleLevel(cube, envS, N, 7.), textureSampleLevel(cube, envS, N, 8.), .5); let fill = amb.rgb + irr(N) * (1. - amb.a); var c = dif * fill * ao;
  let a2 = al * al; let k = nh * nh * (a2 - 1.) + 1.; let D = a2 / (PI * k * k); let G = .5 / max(nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2), 1e-4); let Fr = f0 + (1. - f0) * pow(1. - vh, 5.); c += (dif / PI * (1. - Fr) + min(D * G, 80.) * Fr) * nl * sh * F.sunColor.rgb * PI;
  let e = vec4f(-1., -.0275, -.572, .022) * rough + vec4f(1., .0425, 1.04, -.04); let kk = min(e.x * e.x, exp2(-9.28 * nv)) * e.x + e.y; let ab = vec2f(-1.04, 1.04) * kk + e.zw; let occ = clamp(pow(nv + ao, exp2(-16. * al - 1.)) - 1. + ao, 0., 1.); c += around(normalize(mix(R, N, al * .5)), p, al) * (f0 * ab.x + ab.y) * occ;
  if (coat) { let fr = .055 + .945 * pow(1. - nv, 5.); c *= (1. - fr) * (1. - fr); c += around(R, p, .0004) * fr * mix(1.5, 1., smoothstep(.08, .5, fr)) * smoothstep(.02, .55, ao + nv * .15); /* seen square on, half as bright again as the bare physics gives (at a glancing angle the physics is already a mirror and is left alone): polished lacquer on a car reads glossier to the eye than a single mirror layer accounts for, and it is these reflections that give the body its depth */
    // glints: in the sun, the few flakes that happen to lie at just the right tilt flash one by one. Only close up; further off they are the paint's even sheen
    let close = smoothstep(7., 2., length(F.cam.xyz - p)) * met; if (close > .01 && nl > 0.) { let cell = floor((F.carInv * vec4f(p, 1.)).xyz * 2400.); if (hash3(cell + 31.) > .78) { let Nf = normalize(N + (vec3f(hash3(cell), hash3(cell + 7.), hash3(cell + 13.)) - .5) * .55); let nf = max(dot(Nf, H), 0.); let kf = nf * nf * (.0006 - 1.) + 1.; c += f0 * min(.0006 / (PI * kf * kf) * .25, 300.) * nl * sh * F.sunColor.rgb * PI * .05 * close; } } let kc = nh * nh * (.00012 - 1.) + 1.; c += min(.00012 / (PI * kc * kc) * .25, 900.) * (.04 + .96 * pow(1. - vh, 5.)) * nl * sh * F.sunColor.rgb * PI; }
  return c + alb * em;
}
/// Shadows with a real sun: it is half a degree wide, so an edge blurs with its distance from whatever casts it. First find the caster, then filter to match.
fn shadowAt(p: vec3f, n: vec3f, px: vec2f) -> f32 { let k = cloudShade(p); if (k < .01) { return 0.; } return k * solidShadow(p, n, px); }
fn solidShadow(p: vec3f, n: vec3f, px: vec2f) -> f32 {
  let nl = clamp(dot(n, F.sun.xyz), 0., 1.); let c0 = cascadeSoft(p, ign(px, 11.)); if (c0 < 0) { return 1.; } let a0 = ign(px, 5.) * 2. * PI; var s = 0.;
  if (c0 == 2) { let q = F.cascade[2] * vec4f(p + n * (.35 + .5 * (1. - nl)), 1.); let uv = vec2f(q.x * .5 + .5, .5 - q.y * .5); let z = q.z + .00012 + .0005; let b = textureLoad(brief, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * VALLEY), 0).xy; if (z >= b.y) { return 1.; } if (z < b.x) { return 0.; }
    for (var i = 0; i < 6; i++) { let a = f32(i) * 2.399963 + a0; let r = sqrt((f32(i) + .5) / 6.) * 1.5; s += textureSampleCompareLevel(farMap, shadowCmp, uv + vec2f(cos(a) * r / 8192., sin(a) * r / 2048.), z); } return s / 6.; }
  s = edge(p, n, nl, a0, mapOf(c0), F.cascade[c0], F.splits[c0]); if (s > 0.) { let d = F.dyn * vec4f(p, 1.); if (all(abs(d.xy) < vec2f(.96))) { s = min(s, edge(p, n, nl, a0, 4, F.dyn, 9.)); } } if (s > 0. && F.rival.w > 0.) { let d = F.dyn2 * vec4f(p, 1.); if (all(abs(d.xy) < vec2f(.96))) { s = min(s, edge(p, n, nl, a0, 5, F.dyn2, 9.)); } } return s;
}
/// From one sample's direction to the next, by the golden angle: turning costs four multiplications, a new sine and cosine far more. Only in the lean version, because it rounds differently and Maximum stays as it is to the last pixel.
const TURN = mat2x2f(-.7373688, .6754903, -.6754903, -.7373688);
fn edge(p: vec3f, n: vec3f, nl: f32, a0: f32, map: i32, M: mat4x4f, R: f32) -> f32 { if (LEAN) { return softFew(p, n, nl, a0, map, M, R); } return soft(p, n, nl, a0, map, M, R); }
/// The same for High and below, in fewer reads. One read brings four depths side by side, so four reads see sixteen, where Maximum looks at nine. The first is right in the middle: something thin straight above, like the frame of a car window, would be missed by all the others in every frame. The numbers are fixed: fewer samples for a sharp edge cost more than they save, because then the loops can no longer be written out.
fn softFew(p: vec3f, n: vec3f, nl: f32, a0: f32, map: i32, M: mat4x4f, R: f32) -> f32 {
  let q = p + n * (R / 1024.) * (1.2 + 2.2 * (1. - nl)); let h = M * vec4f(q, 1.); let uv = vec2f(h.x * .5 + .5, .5 - h.y * .5); if (map < 4) { let b = textureLoad(brief, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * 256.) + vec2i(256 * map, i32(VALLEY.y)), 0).xy; if (h.z + .00015 >= b.y) { return 1.; } if (h.z + .0002 < b.x) { return 0.; } } else { let b = select(F.box, F.box2, map == 5); if (any(uv < b.xy) || any(uv > b.zw)) { return 1.; } }
  let wide = .34 / (2. * R); const S = 4; const T = 8; var far = 0.; var w = 0.; var way = vec2f(cos(a0 * 1.7), sin(a0 * 1.7));
  for (var i = 0; i < S; i++) { let z = textureGather(shadowMap, rawS, clamp(uv + way * sqrt(f32(i) / (f32(S) - .5)) * wide, vec2f(.0005), vec2f(.9995)), map); let hit = step(vec4f(h.z + .00015), z); far += dot(hit, z - h.z); w += dot(hit, vec4f(1.)); way = TURN * way; } if (w == 0.) { return 1.; } if (w == f32(S * 4) && far > .00018 * w) { return 0.; }
  let rr = max(clamp(far / w * 1400. * .0078, .010, .34) / (2. * R), 1.2 / 2048.); var s = 0.; way = vec2f(cos(a0), sin(a0)); for (var i = 0; i < T; i++) { s += textureSampleCompareLevel(shadowMap, shadowCmp, uv + way * sqrt((f32(i) + .5) / f32(T)) * rr, map, h.z + .00015); way = TURN * way; } return s / f32(T);
}
/// One map: look for what is in the way, and only where there is an edge nearby take the many samples that blur it.
fn soft(p: vec3f, n: vec3f, nl: f32, a0: f32, map: i32, M: mat4x4f, R: f32) -> f32 {
  let q = p + n * (R / 1024.) * (1.2 + 2.2 * (1. - nl)); let h = M * vec4f(q, 1.); let uv = vec2f(h.x * .5 + .5, .5 - h.y * .5); if (map < 4) { let b = textureLoad(brief, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * 256.) + vec2i(256 * map, i32(VALLEY.y)), 0).xy; if (h.z + .00015 >= b.y) { return 1.; } if (h.z + .0002 < b.x) { return 0.; } } else { let b = select(F.box, F.box2, map == 5); if (any(uv < b.xy) || any(uv > b.zw)) { return 1.; } } /* the searches below would find the same */ var far = 0.; var w = 0.; let wide = .34 / (2. * R); let S = LOOKS; let T = S + 5;
  for (var i = 0; i < S; i++) { let a = f32(i) * 2.399963 + a0 * 1.7; let o = uv + vec2f(cos(a), sin(a)) * sqrt((f32(i) + .5) / f32(S)) * wide; let z = textureLoad(shadowMap, vec2i(clamp(o, vec2f(0.), vec2f(.9995)) * 2048.), map, 0); if (z > h.z + .00015) { far += z - h.z; w += 1.; } } if (w == 0.) { return 1.; } if (w == f32(S) && far > .0016 * f32(S) / 9.) { return 0.; } // no edge within reach: fully lit, or fully shaded
  let r = clamp(far / w * 1400. * .0078, .010, .34) / (2. * R); let rr = max(r, 1.2 / 2048.); var s = 0.; for (var i = 0; i < T; i++) { let a = f32(i) * 2.399963 + a0; s += textureSampleCompareLevel(shadowMap, shadowCmp, uv + vec2f(cos(a), sin(a)) * sqrt((f32(i) + .5) / f32(T)) * rr, map, h.z + .00015); } return s / f32(T);
}
/// Headlamps: two round sealed beams with tungsten filaments, dipped. The light is thrown forward and a little down, wide and flat, with a cut-off above so as not to dazzle;
/// it falls off with the square of the distance, as light from a small lamp does. Its strength is set against the moon the way real lamps compare: a road lit by headlamps is a few times brighter than one lit by a full moon, and anything standing up in the beam far brighter. `inv` takes a point in the world into the car's own space.
fn beams(p: vec3f, N: vec3f, V: vec3f, dif: vec3f, f0: vec3f, rough: f32, inv: mat4x4f) -> vec3f {
  let q = (inv * vec4f(p, 1.)).xyz; if (q.z < 1.6 || q.z > 150. || abs(q.x) > q.z * 1.4 + 4.) { return vec3f(0.); } let Nc = (inv * vec4f(N, 0.)).xyz; let Vc = (inv * vec4f(V, 0.)).xyz; var c = vec3f(0.); let a = max(rough * rough, .004); let a2 = a * a; let nv = max(dot(Nc, Vc), 1e-3);
  for (var i = 0; i < 2; i++) {
    let v = q - LAMP * vec3f(select(-1., 1., i == 1), 1., 1.); let d2 = dot(v, v); let L = -v / sqrt(d2); let nl = dot(Nc, L); let on = select(inv[0].w, inv[1].w, i == 1); /* 0 once it is smashed or torn off, little on a dying battery, when the filament only glows orange */ if (nl <= 0. || on <= 0.) { continue; } let I = lampAt(q, i) * exp(-bankAt(p) * sqrt(d2)) * on * mix(vec3f(1.25, .72, .30), vec3f(1.), smoothstep(.05, .7, on));
    let H = normalize(Vc + L); let nh = max(dot(Nc, H), 0.); let vh = max(dot(Vc, H), 0.); let k = nh * nh * (a2 - 1.) + 1.; let D = a2 / (PI * k * k); let G = .5 / max(nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2), 1e-4); let Fr = f0 + (1. - f0) * pow(1. - vh, 5.);
    c += (dif / PI * (1. - Fr) + min(D * G, 60.) * Fr) * nl * I * PI;
  }
  return c * vec3f(1., .86, .66);
}
/// The sky a car hides from the ground under it.
fn beneath(q: vec3f) -> f32 { if (abs(q.x) < 1.6 && abs(q.z) < 3.2 && q.y < .7) { return mix(textureSampleLevel(under, linS, vec2f(q.x / 3.2, q.z / 6.4) + .5, 0.).r, 1., smoothstep(.05, .6, abs(q.y))); } return 1.; }
/// LEAN is for the modes below Maximum: mirrors look for what they show in fewer, longer steps, and soft shadows take fewer reads (softFew).
override LEAN: bool = false; override LOOKS: i32 = 9;
fn ssr(p: vec3f, r: vec3f, px: vec2f) -> vec4f {
  if (F.q2.y < .5) { return vec4f(0.); }
  var t = .25 + ign(px, 7.) * .5; var last = 0.;
  for (var i = 0; i < 34; i++) {
    let q = F.viewProj * vec4f(p + r * t, 1.); if (q.w <= 0.) { break; } let uv = vec2f(q.x / q.w * .5 + .5, .5 - q.y / q.w * .5); if (any(uv < vec2f(0.)) || any(uv > vec2f(1.))) { break; }
    let zs = F.jitter.w / max(textureLoad(depth, vec2i(uv * F.size.xy), 0), 1e-7); let dz = q.w - zs;
    if (dz > 0. && dz < (t - last) * 1.6 + .25) {
      var lo = last; var hi = t; var huv = uv; for (var k = 0; k < 5; k++) { let m = (lo + hi) * .5; let h = F.viewProj * vec4f(p + r * m, 1.); huv = vec2f(h.x / h.w * .5 + .5, .5 - h.y / h.w * .5); if (h.w > F.jitter.w / max(textureLoad(depth, vec2i(huv * F.size.xy), 0), 1e-7)) { hi = m; } else { lo = m; } }
      let w = F.prevViewProj * vec4f(p + r * hi, 1.); let pu = vec2f(w.x / w.w * .5 + .5, .5 - w.y / w.w * .5); let e = smoothstep(vec2f(0.), vec2f(.08), pu) * smoothstep(vec2f(0.), vec2f(.08), 1. - pu); return vec4f(min(textureSampleLevel(hist, linS, pu, 0.).rgb, vec3f(30.)), e.x * e.y);
    }
    last = t; t = t * 1.17 + .12;
  } return vec4f(0.);
}
/// The same for High and below: longer steps along a line worked out once, and no further once three looks in a row find only sky. Not three in all: gaps between leaves would end it, and crowns get holes in the puddles.
fn ssrFew(p: vec3f, r: vec3f, px: vec2f) -> vec4f {
  if (F.q2.y < .5) { return vec4f(0.); }
  var t = .25 + ign(px, 7.) * .5; var last = 0.; var open = 0; let c0 = F.viewProj * vec4f(p, 1.); let c1 = F.viewProj * vec4f(r, 0.);
  for (var i = 0; i < 20; i++) {
    let q = c0 + c1 * t; if (q.w <= 0.) { break; } let uv = vec2f(q.x / q.w * .5 + .5, .5 - q.y / q.w * .5); if (any(uv < vec2f(0.)) || any(uv > vec2f(1.))) { break; }
    let zd = textureLoad(depth, vec2i(uv * F.size.xy), 0); open = select(0, open + 1, zd == 0.); if (open == 3) { break; } let zs = F.jitter.w / max(zd, 1e-7); let dz = q.w - zs;
    if (dz > 0. && dz < (t - last) * 1.6 + .25) {
      var lo = last; var hi = t; var huv = uv; for (var k = 0; k < 5; k++) { let m = (lo + hi) * .5; let h = c0 + c1 * m; huv = vec2f(h.x / h.w * .5 + .5, .5 - h.y / h.w * .5); if (h.w > F.jitter.w / max(textureLoad(depth, vec2i(huv * F.size.xy), 0), 1e-7)) { hi = m; } else { lo = m; } }
      let w = F.prevViewProj * vec4f(p + r * hi, 1.); let pu = vec2f(w.x / w.w * .5 + .5, .5 - w.y / w.w * .5); let e = smoothstep(vec2f(0.), vec2f(.08), pu) * smoothstep(vec2f(0.), vec2f(.08), 1. - pu); return vec4f(min(textureSampleLevel(hist, linS, pu, 0.).rgb, vec3f(30.)), e.x * e.y);
    }
    last = t; t = t * 1.32 + .2;
  } return vec4f(0.);
}
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
/// Drawn rather than computed, so glass and smoke can be laid on top in the same go, before the picture ever leaves the chip.
@fragment fn fs(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let px = at.xy; let g = vec2u(px); let uv = px * F.size.zw; let d = textureLoad(depth, g.xy, 0); let p = worldAt(uv, d); let V = normalize(F.cam.xyz - p); let fog = textureSampleLevel(fogT, linS, uv, 0.);
  if (d == 0.) { let sk = skyAt(-V); var s = min(sk.rgb, vec3f(400.)); if (F.shock.w > .003 && V.y < 0.) { s += starsAt(-V) * F.shock.w * sk.a; } return vec4f(s * mix(.55, 1., fog.a) + fog.rgb, 1.); }
  let A = textureLoad(gA, g.xy, 0); let M = textureLoad(gN, g.xy, 0); var alb = A.rgb * A.rgb; var N = octDec(M.xy); let car = M.z > 3.5; let mz = select(M.z, M.z - 4., car); let coat = mz > 1.5; var rough = select(mz, mz - 2., coat); let leaf = max((A.a - .51) / .49, 0.); let met = select(min(A.a / .49, 1.), 0., A.a > .5); let cav = select(1., 1. + M.w, M.w <= 0.); let em = max(M.w, 0.);
  var ss = 1.; if (F.q2.x > .5) { ss = textureSampleLevel(aoT, linS, uv, 0.).r; } if (car) { return vec4f(shadeCar(p, N, V, alb, met, rough, coat, cav, ss, em, px) * fog.a + fog.rgb, 1.); }
  // Rain: water fills the pores of a surface, so it scatters less light back and looks darker and more saturated, and the film on top makes it shinier (Lagarde, "Physically based wet surfaces", 2013).
  // Where level ground dips, water stands in puddles: flat mirrors, shivering where drops land.
  if (F.shock.y > .01) { let w = F.shock.y; let flat = smoothstep(.80, .985, N.y); let soak = select(1., .35, leaf > 0.); alb = alb * mix(vec3f(1.), mix(vec3f(.42), alb + .32, .5), w * soak * .85); rough = mix(rough, min(rough, .30), w * .8 * mix(.4, 1., flat));
    let pud = w * flat * smoothstep(.56, .70, noise3(vec3f(p.xz * .19, 3.)) * .62 + noise3(vec3f(p.xz * .71, 7.)) * .38) * select(1., 0., leaf > 0.);
    if (pud > 0.) { var rip = vec2f(0.); /* each drop that lands sends out a ring that widens and dies in under a second */ for (var l = 0; l < 2; l++) { let g = p.xz * mix(3.1, 5.3, f32(l)) + f32(l) * 7.7; let ce = floor(g); let hh = hash3(vec3f(ce, f32(l) + 4.)); let tt = fract(F.cam.w * (1.1 + hh * .5) + hh * 7.); let o = g - ce - (.25 + .5 * vec2f(hash3(vec3f(ce, 11.)), hash3(vec3f(ce, 17.)))); let r = length(o); let wv = sin((r - tt * .55) * 60.) * smoothstep(.07, 0., abs(r - tt * .55)) * (1. - tt) * (1. - tt); rip += o / max(r, .01) * wv; } rip *= F.shock.z * .16; N = normalize(mix(N, vec3f(rip.x, 1., rip.y), pud)); rough = mix(rough, .035, pud); alb *= mix(1., .55, pud); } }
  var ao = pow(ss, 1.35) * cav * beneath((F.carInv * vec4f(p, 1.)).xyz); if (F.rival.w > 0.) { ao *= beneath((F.rivalInv * vec4f(p, 1.)).xyz); }
  let nv = max(dot(N, V), 1e-3); let f0 = mix(vec3f(.04), alb, met); let dif = alb * (1. - met);
  let Ls = F.sun.xyz; let nl = max(dot(N, Ls), 0.); var c = vec3f(0.); var sh = 0.; if (leaf > 0.) { sh = shadowAt(p, normalize(N * step(0., dot(N, Ls)) * .5 + Ls), px); } else if (nl > 0.) { sh = shadowAt(p, N, px); }
  if (nl > 0.) {
    let H = normalize(V + Ls); let nh = max(dot(N, H), 0.); let vh = max(dot(V, H), 0.); let a = max(rough * rough, .004); let a2 = a * a; let k = nh * nh * (a2 - 1.) + 1.;
    let D = a2 / (PI * k * k); let G = .5 / max(nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2), 1e-4); let Fr = f0 + (1. - f0) * pow(1. - vh, 5.);
    c += (dif / PI * (1. - Fr) + min(D * G, 60.) * Fr * select(1., .30, leaf > 0.) /* leaves and blades hang every way and hide each other's shine */) * nl * sh * F.sunColor.rgb * PI;
  }
  if (leaf > 0.) { let th = max(dot(-N, Ls), 0.) * .75 + .25; let fw = pow(max(dot(-V, Ls), 0.), 5.); c += alb * mix(vec3f(1.15, .92, .26), vec3f(.78, 1.18, .34), clamp((alb.g - alb.r) / max(alb.g, .001) * 3., 0., 1.)) * F.sunColor.rgb * sh * leaf * (th * .62 + fw * mix(1.5, .55, step(.70, leaf))) * (1. - .82 * F.car.w); }
  let R = reflect(-V, N); var spec = textureSampleLevel(env, envS, envUv(normalize(mix(R, N, rough * rough * .6))), rough * 5.).rgb; 
  spec *= mix(1., smoothstep(-.25, .25, R.y), .85); if (rough < .34) { var s: vec4f; if (LEAN) { s = ssrFew(p + N * .04, R, px); } else { s = ssr(p + N * .04, R, px); } spec = mix(spec, s.rgb, s.a * smoothstep(.34, .18, rough)); }
  let e = vec4f(-1., -.0275, -.572, .022) * rough + vec4f(1., .0425, 1.04, -.04); let k = min(e.x * e.x, exp2(-9.28 * nv)) * e.x + e.y; let ab = vec2f(-1.04, 1.04) * k + e.zw;
  c += dif * irr(N) * ao; c += spec * (f0 * ab.x + ab.y) * mix(clamp(pow(nv + ao, exp2(-16. * rough - 1.)) - 1. + ao, 0., 1.), 1., step(rough, .06)); c += alb * em; if (F.more.x > .01) { var hl = beams(p, N, V, dif, f0, rough, F.carInv); if (F.rival.w > 0.) { hl += beams(p, N, V, dif, f0, rough, F.rivalInv); } c += hl * F.more.x * mix(.35, 1., ao); }
  return vec4f(c * fog.a + fog.rgb, 1.);
}
