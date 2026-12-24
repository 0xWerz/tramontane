// The camera's lens. It is sharp at one distance only, and only while a film shot is on: nothing of this runs while you drive.
// A point nearer or further than that is spread into a disc, the shape of the hole in the lens. How it is done follows Jimenez ("Next Generation Post Processing in Call of Duty", 2014) and
// Abadie ("A Life of a Bokeh", 2018): what lies behind the sharp plane and what lies in front of it are blurred apart, each sample only as far as its own disc reaches; what is in front melts over what is
// behind it, which is filled in from its surroundings; and every small bright thing is taken out first and drawn as a real disc, so that a lamp is round and has an edge. Things only a little out of focus are done at full size.
struct Lens { full: vec4f, half: vec4f, k: vec4f, shape: vec4f, n: vec4f, hole: array<vec4f, 120> };
// full, half: size of the picture and of the half-size one, and one over it | k: how far away it is sharp (m), radius of the blur (pixels of the full picture) for every 1/m of difference, the widest it may be, near plane
// shape: how much the disc is squeezed sideways and stretched upwards, how much the barrel of the lens cuts off towards the corners, how bright the rim is | n: rings of samples, side of a tile, 1 on the first picture, brightness of a highlight
// hole: where the samples lie in the opening (xy, 1 at the edge), which ring they belong to (z)
@group(0) @binding(0) var<uniform> L: Lens;
fn grow(z: f32) -> f32 { return clamp(L.k.y * (1. / L.k.x - 1. / max(z, .05)), -L.k.z, L.k.z); } // radius of the disc in pixels of the full picture: above zero behind the sharp plane, below zero in front of it
/// How many samples of evenly spaced rings lie inside a disc this many rings wide: what one sample has to be divided by so that an even surface stays exactly as bright as it was.
fn inside(t: f32) -> f32 { if (t < .5) { return 1.; } let k = floor(t + .5); return 1. + 4. * k * (k - 1.) + 8. * k * (t - k + .5); }
/// Towards the corners the barrel of the lens hides part of its opening, and discs become cat's eyes that lie round the middle of the picture. o: a place in the opening, at: a place in the picture (-1 to 1).
fn open(o: vec2f, at: vec2f) -> f32 { let s = at * vec2f(1., L.full.y / L.full.x) * L.shape.z; return smoothstep(1.06, .94, length(o + s)); }

// 1. How far out of focus every pixel is, steadied over time in the same way as the picture itself: otherwise every edge would shiver.
@group(0) @binding(1) var depthT: texture_depth_2d;
@group(0) @binding(2) var velT: texture_2d<f32>;
@group(0) @binding(3) var wasT: texture_2d<f32>;
@group(0) @binding(4) var linS: sampler;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
@fragment fn fsCoc(@builtin(position) fp: vec4f) -> @location(0) vec4f {
  let ds = vec2f(textureDimensions(depthT)); let q = vec2i((fp.xy * L.full.zw - vec2f(L.hole[3].w, L.hole[4].w)) * ds); /* a picture that was drawn small knows only the distance of the spots it looked at */ let mx = vec2i(ds) - 1; var lo = 1e9; var hi = -1e9; var c0 = 0.; var near = -1.; var at = q;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let s = clamp(q + vec2i(x, y), vec2i(0), mx); let d = textureLoad(depthT, s, 0); let c = grow(L.k.w / max(d, 1e-7)); lo = min(lo, c); hi = max(hi, c); if (x == 0 && y == 0) { c0 = c; } if (d > near) { near = d; at = s; } } }
  let uv = fp.xy * L.full.zw - textureLoad(velT, at, 0).xy; if (L.n.z > .5 || any(uv < vec2f(0.)) || any(uv > vec2f(1.))) { return vec4f(c0, 0., 0., 1.); }
  return vec4f(mix(clamp(textureSampleLevel(wasT, linS, uv, 0.).x, lo, hi), c0, .1), 0., 0., 1.);
}

// 2. Half size. Where near and far meet in one pixel the nearer wins, and only what is about as near is averaged with it, so the two never mix.
@group(0) @binding(1) var sharpT: texture_2d<f32>;
@group(0) @binding(2) var cocT: texture_2d<f32>;
@group(0) @binding(3) var halfO: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn halve(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(L.full.xy) - 1; var c: array<vec4f, 4>; var n = 1e9;
  for (var i = 0; i < 4; i++) { let q = min(vec2i(g.xy) * 2 + vec2i(i & 1, i >> 1), mx); c[i] = vec4f(textureLoad(sharpT, q, 0).rgb, textureLoad(cocT, q, 0).x); n = min(n, c[i].a); }
  var s = vec3f(0.); var w = 0.; for (var i = 0; i < 4; i++) { let k = max(1. - abs(c[i].a - n) * .5, 0.); s += c[i].rgb * k; w += k; } textureStore(halfO, g.xy, vec4f(s / w, n * .5));
}

// 3. Small bright things are taken out of the half-size picture, one spark for each two by two pixels, to be drawn as discs of their own.
struct Spark { at: vec4f, light: vec4f };
struct Sparks { corners: u32, count: atomic<u32>, first: u32, base: u32, asked: atomic<u32> };
@group(0) @binding(1) var rawT: texture_2d<f32>;
@group(0) @binding(2) var clearO: texture_storage_2d<rgba16float, write>;
@group(0) @binding(3) var<storage, read_write> sparks: array<Spark>;
@group(0) @binding(4) var<storage, read_write> todo: Sparks;
@group(0) @binding(5) var<storage, read> ev: array<f32, 4>;
fn bright(c: vec3f) -> f32 { return max(c.r, max(c.g, c.b)); }
@compute @workgroup_size(8, 8) fn pick(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(L.half.xy) - 1; let o = vec2i(g.xy) * 2; if (any(o > mx)) { return; } var c: array<vec4f, 4>; var wide = 0.; var top = 0.; for (var i = 0; i < 4; i++) { c[i] = textureLoad(rawT, min(o + vec2i(i & 1, i >> 1), mx), 0); wide = max(wide, abs(c[i].a)); top = max(top, bright(c[i].rgb)); }
  // what is round about it, no further off than its own disc reaches: a big bright surface blurs well enough without this
  let least = .16 / max(L.n.w * ev[0], 1e-6); var ring = 0.; if (wide > 2. && top > least) { let r = clamp(wide * .75, 3., 14.); for (var i = 0; i < 12; i++) { let a = f32(i) * 2.399963; let p = vec2i(vec2f(o) + 1. + vec2f(cos(a), sin(a)) * r * (.45 + .55 * f32(i & 3) / 3.)); ring += min(bright(textureLoad(rawT, clamp(p, vec2i(0), mx), 0).rgb), top) / 12.; } }
  let keep = max(least, ring * 1.6); var sum = vec3f(0.); var place = vec3f(0.); var tot = 0.;
  for (var i = 0; i < 4; i++) { let l = bright(c[i].rgb); let e = max(l - keep, 0.) * smoothstep(2., 4., abs(c[i].a)); let q = o + vec2i(i & 1, i >> 1); if (e > 0.) { let b = c[i].rgb * (e / l); sum += b; place += vec3f(vec2f(q) + .5, c[i].a) * e; tot += e; c[i] = vec4f(c[i].rgb - b, c[i].a); } if (all(q <= mx)) { textureStore(clearO, q, c[i]); } }
  if (tot > least * .05) { let i = atomicAdd(&todo.asked, 1u); if (i < arrayLength(&sparks)) { sparks[i] = Spark(vec4f(place / tot, 0.), vec4f(sum, 0.)); atomicMax(&todo.count, i + 1u); } }
}

// 4. Smaller copies for the wide discs, near and far kept apart in the same way.
@group(0) @binding(1) var bigT: texture_2d<f32>;
@group(0) @binding(2) var smallO: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn shrink(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(textureDimensions(bigT)) - 1; var c: array<vec4f, 4>; var n = 1e9; for (var i = 0; i < 4; i++) { c[i] = textureLoad(bigT, min(vec2i(g.xy) * 2 + vec2i(i & 1, i >> 1), mx), 0); n = min(n, c[i].a); }
  var s = vec4f(0.); var w = 0.; for (var i = 0; i < 4; i++) { let k = max(1. - abs(c[i].a - n) * .5, 0.); s += c[i] * k; w += k; } textureStore(smallO, g.xy, s / w);
}

// The same once more, only of what lies behind the sharp plane, the furthest first. Where there is nothing of that in a pixel it takes the colour of what is next to it, but counts for nothing (a = 0): a blurred background then never
// picks up any of the face in front of it, which is what gives a cheap blur its halo.
@group(0) @binding(1) var backT: texture_2d<f32>;
@group(0) @binding(2) var backO: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn behind(@builtin(global_invocation_id) g: vec3u) {
  let q = vec2i(g.xy); let mx = vec2i(textureDimensions(backT)) - 1; let c = textureLoad(backT, min(q, mx), 0); if (c.a > .75) { textureStore(backO, g.xy, c); return; }
  var s = vec3f(0.); var w = 0.; for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let v = textureLoad(backT, clamp(q + vec2i(x, y), vec2i(0), mx), 0); if (v.a > .75) { s += v.rgb; w += 1.; } } } textureStore(backO, g.xy, vec4f(select(c.rgb, s / max(w, 1.), w > 0.), 0.));
}
@compute @workgroup_size(8, 8) fn further(@builtin(global_invocation_id) g: vec3u) {
  let q = vec2i(g.xy) * 2; let mx = vec2i(textureDimensions(backT)) - 1; var n = 0.; var all = vec3f(0.); var c: array<vec4f, 4>; for (var i = 0; i < 4; i++) { c[i] = textureLoad(backT, min(q + vec2i(i & 1, i >> 1), mx), 0); n = max(n, c[i].a); all += c[i].rgb * .25; }
  if (n > .75) { var s = vec4f(0.); var w = 0.; for (var i = 0; i < 4; i++) { let k = max(1. - abs(c[i].a - n) / (1. + n * .3), 0.); s += c[i] * k; w += k; } textureStore(backO, g.xy, s / w); return; }
  var s = vec3f(0.); var w = 0.; for (var y = -1; y <= 2; y++) { for (var x = -1; x <= 2; x++) { let v = textureLoad(backT, clamp(q + vec2i(x, y), vec2i(0), mx), 0); if (v.a > .75) { s += v.rgb; w += 1.; } } } textureStore(backO, g.xy, vec4f(select(all, s / max(w, 1.), w > 0.), 0.));
}

// 5. The widest near disc and the widest far disc in each tile, and then how far those of its neighbours reach into it.
@group(0) @binding(1) var tileT: texture_2d<f32>;
@group(0) @binding(2) var tileO: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(4, 4) fn tiles(@builtin(global_invocation_id) g: vec3u) {
  let t = i32(L.n.y); let mx = vec2i(L.half.xy) - 1; let o = vec2i(g.xy) * t; var r = vec2f(0.); for (var y = 0; y < t; y++) { for (var x = 0; x < t; x++) { let c = textureLoad(tileT, min(o + vec2i(x, y), mx), 0).a; r = max(r, vec2f(-c, c)); } } textureStore(tileO, g.xy, vec4f(r, 0., 0.));
}
@compute @workgroup_size(8, 8) fn reach(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(textureDimensions(tileT)) - 1; var r = vec2f(0.); for (var y = -3; y <= 3; y++) { for (var x = -3; x <= 3; x++) { let c = textureLoad(tileT, clamp(vec2i(g.xy) + vec2i(x, y), vec2i(0), mx), 0).xy; let gap = length(max(abs(vec2f(f32(x), f32(y))) - 1., vec2f(0.))) * L.n.y; r = max(r, select(vec2f(0.), c, c * L.shape.y + 2. > vec2f(gap))); } } textureStore(tileO, g.xy, vec4f(r, 0., 0.));
}

// 6. The blur itself: behind the sharp plane (one picture) and in front of it (another, with how much of what is behind it still shows).
@group(0) @binding(1) var seenT: texture_2d<f32>;
@group(0) @binding(2) var tileR: texture_2d<f32>;
@group(0) @binding(3) var triS: sampler;
@group(0) @binding(4) var farO: texture_storage_2d<rgba16float, write>;
@group(0) @binding(5) var nearO: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var restT: texture_2d<f32>;
@compute @workgroup_size(8, 8) fn blur(@builtin(global_invocation_id) g: vec3u) {
  let q = vec2i(g.xy); if (any(q >= vec2i(L.half.xy))) { return; } let uv = (vec2f(g.xy) + .5) * L.half.zw; let at = uv * 2. - 1.; let c = textureLoad(seenT, q, 0); let rings = L.n.x; let N = i32(4. * rings * (rings + 1.)); let size = vec2f(L.shape.x, L.shape.y) * L.half.zw;
  var far = c.rgb; let hides = c.a < -.75;
  if (c.a > .5 || hides) { // something near hides what is behind it: then look round its edge for what that may be
    let R = select(c.a, -c.a * 1.25 + 1., hides); let s = R / (rings + .5); let lod = clamp(log2(s * 1.15) + select(0., 1.4, hides), 0., 4.); let w0 = select(1. / inside(rings + .5), .0001, hides); var sum = c.rgb * w0; var w = w0;
    for (var i = 0; i < N; i++) { let h = L.hole[i]; var v: vec4f; var k = 0.;
      if (hides) { v = textureSampleLevel(seenT, triS, uv + h.xy * R * size, lod); k = smoothstep(c.a * .55, c.a * .2, v.a) / (40. + 160. * h.z); } else { v = textureSampleLevel(restT, triS, uv + h.xy * R * size, lod); let t = min(v.a, c.a) / s; k = clamp(t - h.z + .5, 0., 1.) / inside(t) * open(-h.xy, at); let e = h.z / max(t, 1.); k *= 1. + L.shape.w * (e * e * e * e - .33); }
      sum += v.rgb * k; w += k; }
    far = sum / w; }
  var near = vec4f(0.); let T = textureSampleLevel(tileR, triS, (vec2f(g.xy) + .5) / (L.n.y * vec2f(textureDimensions(tileR))), 0.).x; let R = max(max(T, -c.a), 0.);
  if (R > 1.) { let s = R / (rings + .5); let lod = clamp(log2(s * 1.15), 0., 3.); let t0 = max(-c.a, 0.) / s; let w0 = smoothstep(.75, 1.75, -c.a) / inside(t0); var sum = c.rgb * w0; var w = w0; var a = w0; var seen = 1.;
    for (var i = 0; i < N; i++) { let h = L.hole[i]; let v = textureSampleLevel(seenT, triS, uv + h.xy * R * size, lod); let t = max(-v.a, 0.) / s; let o = open(-h.xy, at); let k = clamp(t - h.z + .5, 0., 1.) / inside(t) * smoothstep(.75, 1.75, -v.a) * o; seen += o; let e = h.z / max(t, 1.); let b = k * (1. + L.shape.w * (e * e * e * e - .33)); sum += v.rgb * b; w += b; a += k; }
    a = clamp(a * (f32(N) + 1.) / seen * 1.04, 0., 1.); near = vec4f(sum / max(w, 1e-5) * a, a); }
  textureStore(farO, g.xy, vec4f(far, 1.)); textureStore(nearO, g.xy, near);
}

// 7. The sparks, each a disc in the shape of the opening. Light is only spread out, never added: the wider the disc the fainter it is.
@group(0) @binding(1) var<storage, read> lit: array<Spark>;
@group(0) @binding(2) var behindT: texture_2d<f32>;
struct Disc { @builtin(position) clip: vec4f, @location(0) o: vec2f, @location(1) @interpolate(flat) light: vec3f, @location(2) @interpolate(flat) r: f32, @location(3) @interpolate(flat) at: vec2f };
@vertex fn vsSpark(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> Disc {
  let q = lit[i]; let r = abs(q.at.z); let o = vec2f(f32(v & 1u), f32((v >> 1u) & 1u)) * 2. - 1.; let e = o * (r + 1.5) / r; let at = q.at.xy * L.half.zw * 2. - 1.; let p = at + e * r * L.shape.xy * L.half.zw * 2.; return Disc(vec4f(p.x, -p.y, 0., 1.), e, q.light.rgb / (PI * r * r), q.at.z, at);
}
struct Two { @location(0) far: vec4f, @location(1) near: vec4f };
@fragment fn fsSpark(d: Disc) -> Two {
  let r = abs(d.r); let blades = L.hole[0].w; let round = L.hole[1].w; let turn = L.hole[2].w; let a = atan2(d.o.y, d.o.x) - turn; let seg = 2. * PI / blades; let edge = mix(cos(seg * .5) / cos(a - seg * (floor(a / seg) + .5)), 1., round); let e = length(d.o) / edge; let soft = 1. / r;
  var k = smoothstep(1. + soft, 1. - soft, e) * open(d.o, d.at); if (k <= 0.) { discard; } k *= 1. + L.shape.w * (e * e * e * e - .33);
  let c = textureLoad(behindT, vec2i(d.clip.xy), 0).a; let tint = mix(vec3f(1.), select(vec3f(1.10, .96, 1.06), vec3f(.93, 1.04, 1.02), d.r > 0.), smoothstep(.72, 1., e)); let light = d.light * k * tint;
  if (d.r < 0.) { return Two(vec4f(0.), vec4f(light, 0.)); } return Two(vec4f(light * select(smoothstep(.25, .7, c / r), 1., c < -.75), 0.), vec4f(0.));
}

// 8. Put together at full size.
@group(0) @binding(1) var fullT: texture_2d<f32>;
@group(0) @binding(2) var cT: texture_2d<f32>;
@group(0) @binding(3) var halfT: texture_2d<f32>;
@group(0) @binding(4) var farT: texture_2d<f32>;
@group(0) @binding(5) var nearT: texture_2d<f32>;
@group(0) @binding(6) var mixS: sampler;
@group(0) @binding(7) var outO: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn join(@builtin(global_invocation_id) g: vec3u) {
  let q = vec2i(g.xy); if (any(q >= vec2i(L.full.xy))) { return; } let uv = (vec2f(g.xy) + .5) * L.full.zw; let c = textureLoad(cT, q, 0).x; var o = textureLoad(fullT, q, 0).rgb; let r = abs(c);
  if (r > .3 && r < 4.2) { var w = 1.; for (var i = 0; i < 24; i++) { let h = L.hole[i]; let d = h.z * .5 * r; let p = uv + h.xy / (h.z / (L.n.x + .5)) * d * L.full.zw * L.shape.xy; let s = abs(textureSampleLevel(cT, mixS, p, 0.).x); let k = clamp(min(s, r) - d + .75, 0., 1.); o += textureSampleLevel(fullT, mixS, p, 0.).rgb * k; w += k; } o /= w; }
  // Along the outline of something sharp a pixel is part of it and part of what is blurred behind it: the two are taken apart, or the outline would be a flight of steps.
  var lo = c; var hi = c; var own = q; if (c > -2.) { for (var i = 0; i < 9; i++) { let t = clamp(q + vec2i(i % 3 - 1, i / 3 - 1), vec2i(0), vec2i(L.full.xy) - 1); let v = textureLoad(cT, t, 0).x; hi = max(hi, v); if (v < lo) { lo = v; own = t; } } }
  let rim = hi > 4.2 && lo > -2. && lo < 2.2 && hi - lo > 4.; let part = clamp((c - lo) / max(hi - lo, 1e-3), 0., 1.); if (rim) { o = mix(o, textureLoad(fullT, own, 0).rgb, smoothstep(.04, .3, part)); } let want = select(c, hi, rim);
  let k = select(smoothstep(2.2, 4.2, r), part, rim);
  if (k > 0.) { let p = uv * L.half.xy - .5; let b = vec2i(floor(p)); let f = fract(p); let mx = vec2i(L.half.xy) - 1; var s = vec3f(0.); var w = 0.; /* never take the blur of something at another distance */
    for (var i = 0; i < 4; i++) { let u = vec2i(i & 1, i >> 1); let t = clamp(b + u, vec2i(0), mx); let e = mix(1. - f, f, vec2f(u)); let v = textureLoad(halfT, t, 0).a * 2.; let j = (e.x * e.y + .002) / (.04 + min(abs(v - want) / (1. + abs(want)), 1.)); s += textureLoad(farT, t, 0).rgb * j; w += j; } o = mix(o, s / w, k); }
  let n = textureSampleLevel(nearT, mixS, uv, 0.); textureStore(outO, g.xy, vec4f(o * (1. - n.a) + n.rgb, 1.));
}
