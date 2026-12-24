// Packs a picture into BC7 blocks, a quarter of the memory, on the graphics chip while the game loads. Every block of 4 by 4 pixels is tried two ways and the one with the smaller error is kept:
// mode 6 puts all four channels on one line with sixteen steps, which suits colours; mode 5 gives one channel a line of its own, which suits a leaf's outline or a roughness that has nothing to do with the rest.
// The layout of the bits is from the Khronos Data Format Specification, "BC7". Values are the stored bytes, so colours are packed as they are kept, in sRGB.
@group(0) @binding(0) var pic: texture_2d<f32>;
@group(0) @binding(1) var<storage, read_write> out: array<vec4u>;
/// x: blocks from one row to the next in the output. y: where this picture starts, in blocks. zw: blocks across and down.
@group(0) @binding(2) var<uniform> at: vec4u;
/// How much an error in each channel matters.
@group(0) @binding(3) var<uniform> care: vec4f;
var<private> px: array<vec4f, 16>;
var<private> bits: vec4u;
var<private> pos: u32;
fn put(v: u32, n: u32) { let w = pos >> 5u; let s = pos & 31u; bits[w] |= v << s; if (s + n > 32u) { bits[w + 1u] |= v >> (32u - s); } pos += n; }
const W4 = array<f32, 16>(0., 4., 9., 13., 17., 21., 26., 30., 34., 38., 43., 47., 51., 55., 60., 64.);
const W2 = array<f32, 4>(0., 21., 43., 64.);
/// The line through the pixels along which they differ most, by repeated multiplication with their spread.
fn along(mean: vec4f, use4: vec4f) -> vec4f { var c0 = vec4f(0.); var c1 = vec4f(0.); var c2 = vec4f(0.); var c3 = vec4f(0.); for (var i = 0; i < 16; i++) { let d = (px[i] - mean) * use4; c0 += d * d.x; c1 += d * d.y; c2 += d * d.z; c3 += d * d.w; }
  var v = vec4f(c0.x, c1.y, c2.z, c3.w); if (dot(v, v) < 1e-6) { return vec4f(0.); } v = normalize(v + vec4f(.001, .002, .003, .004)); for (var k = 0; k < 6; k++) { let n = vec4f(dot(c0, v), dot(c1, v), dot(c2, v), dot(c3, v)); let l = length(n); if (l < 1e-6) { break; } v = n / l; } return v; }
struct Six { a: vec4f, b: vec4f, err: f32 };
var<private> ix: array<u32, 16>;
/// Mode 6: ends of seven bits and one shared low bit each. Gives the ends as stored bytes and leaves the steps in ix.
fn snap6(v: vec4f) -> vec4f { let c = clamp(v, vec4f(0.), vec4f(255.)); let e0 = round(c / 2.) * 2.; let q0 = min(e0, vec4f(254.)); let q1 = clamp(round((c - 1.) / 2.) * 2. + 1., vec4f(1.), vec4f(255.)); let d0 = (q0 - c) * care; let d1 = (q1 - c) * care; return select(q1, q0, dot(d0, d0) <= dot(d1, d1)); }
fn fit6(a: vec4f, b: vec4f) -> f32 { let d = (b - a) * care; let dd = max(dot(d, d), 1e-6); var e = 0.; for (var i = 0; i < 16; i++) { let t = clamp(dot((px[i] - a) * care, d) / dd, 0., 1.); let g = i32(t * 15. + .5); var best = 1e9; var bk = 0; for (var k = max(g - 1, 0); k <= min(g + 1, 15); k++) { let r = (floor((a * (64. - W4[k]) + b * W4[k] + 32.) / 64.) - px[i]) * care; let q = dot(r, r); if (q < best) { best = q; bk = k; } } ix[i] = u32(bk); e += best; } return e; }
/// Better ends for the steps already chosen: the least squares answer.
fn again(steps: u32) -> array<vec4f, 2> { var aa = 0.; var ab = 0.; var bb = 0.; var ax = vec4f(0.); var bx = vec4f(0.); for (var i = 0; i < 16; i++) { var w = 0.; if (steps == 16u) { w = W4[ix[i]] / 64.; } else { w = W2[ix[i]] / 64.; } let u = 1. - w; aa += u * u; ab += u * w; bb += w * w; ax += px[i] * u; bx += px[i] * w; } let det = aa * bb - ab * ab; if (abs(det) < 1e-4) { let m = (ax + bx) / 16.; return array<vec4f, 2>(m, m); } return array<vec4f, 2>((ax * bb - bx * ab) / det, (bx * aa - ax * ab) / det); }
fn ends(mean: vec4f, dir: vec4f) -> array<vec4f, 2> { var lo = 1e9; var hi = -1e9; for (var i = 0; i < 16; i++) { let t = dot(px[i] - mean, dir); lo = min(lo, t); hi = max(hi, t); } return array<vec4f, 2>(mean + dir * lo, mean + dir * hi); }
fn snap7(v: vec4f) -> vec4f { let q = clamp(round(v * 127. / 255.), vec4f(0.), vec4f(127.)); return q * 2. + floor(q / 64.); }
/// Mode 5 on pixels whose lone channel has been moved to w: three channels on a line of four steps, w on its own.
var<private> iw: array<u32, 16>;
fn fit5(a: vec4f, b: vec4f, c: vec3f) -> f32 { var e = 0.; let d = (b.xyz - a.xyz) * c; let dd = max(dot(d, d), 1e-6); for (var i = 0; i < 16; i++) { let g = i32(clamp(dot((px[i].xyz - a.xyz) * c, d) / dd, 0., 1.) * 3. + .5); var best = 1e9; var bk = 0; for (var k = max(g - 1, 0); k <= min(g + 1, 3); k++) { let r = (floor((a.xyz * (64. - W2[k]) + b.xyz * W2[k] + 32.) / 64.) - px[i].xyz) * c; let q = dot(r, r); if (q < best) { best = q; bk = k; } } ix[i] = u32(bk); e += best; } return e; }
fn lone(a: f32, b: f32, c: f32) -> f32 { var e = 0.; for (var i = 0; i < 16; i++) { var best = 1e9; var bk = 0; for (var k = 0; k < 4; k++) { let r = (floor((a * (64. - W2[k]) + b * W2[k] + 32.) / 64.) - px[i].w) * c; if (r * r < best) { best = r * r; bk = k; } } iw[i] = u32(bk); e += best; } return e; }
fn turn(v: vec4f, r: u32) -> vec4f { switch r { case 1u: { return v.wyzx; } case 2u: { return v.xwzy; } case 3u: { return v.xywz; } default: { return v; } } }
@compute @workgroup_size(8, 8) fn squeeze(@builtin(global_invocation_id) g: vec3u) {
  if (any(g.xy >= at.zw)) { return; } let mx = vec2i(textureDimensions(pic)) - 1; var mean = vec4f(0.); for (var i = 0; i < 16; i++) { let q = vec2i(g.xy) * 4 + vec2i(i & 3, i >> 2); px[i] = round(textureLoad(pic, min(q, mx), 0) * 255.); mean += px[i]; } mean /= 16.;
  var E = array<vec4f, 2>(mean, mean); { let inv = 1. / max(care, vec4f(.01)); let dir = along(mean, care); let l = length(dir * inv); if (l > 0.) { E = ends(mean, dir * inv / l); } }
  var A = snap6(E[0]); var B = snap6(E[1]); var e6 = fit6(A, B); var keep = ix; for (var k = 0; k < 2; k++) { let t = again(16u); let a = snap6(t[0]); let b = snap6(t[1]); let e = fit6(a, b); if (e < e6) { e6 = e; A = a; B = b; keep = ix; } else { break; } }
  // one channel at a time on a line of its own
  var e5 = 1e9; var rot = 0u; var A5 = vec4f(0.); var B5 = vec4f(0.); var k5 = ix; var w5 = iw; let raw = px;
  if (e6 > 24.) { for (var r = 0u; r < 4u; r++) { let c = turn(care, r); if (c.w <= 0.) { continue; } var m = vec4f(0.); var lo = 255.; var hi = 0.; for (var i = 0; i < 16; i++) { px[i] = turn(raw[i], r); m += px[i]; lo = min(lo, px[i].w); hi = max(hi, px[i].w); } m /= 16.; let dir = along(m, vec4f(c.xyz, 0.)) * vec4f(1., 1., 1., 0.); let ee = ends(m, dir); var a = snap7(ee[0]); var b = snap7(ee[1]); var e = fit5(a, b, c.xyz); var kk = ix; { let t = again(4u); let a1 = snap7(t[0]); let b1 = snap7(t[1]); let e1 = fit5(a1, b1, c.xyz); if (e1 < e) { e = e1; a = a1; b = b1; kk = ix; } } e += lone(lo, hi, c.w); if (e < e5) { e5 = e; rot = r; A5 = vec4f(a.xyz, lo); B5 = vec4f(b.xyz, hi); k5 = kk; w5 = iw; } } }
  bits = vec4u(0u); pos = 0u;
  if (e6 <= e5) { var a = vec4u(A); var b = vec4u(B); var f = 0u; if (keep[0] >= 8u) { let t = a; a = b; b = t; f = 15u; } put(64u, 7u); for (var c = 0; c < 4; c++) { put(a[c] >> 1u, 7u); put(b[c] >> 1u, 7u); } put(a.x & 1u, 1u); put(b.x & 1u, 1u); for (var i = 0; i < 16; i++) { put(keep[i] ^ f, select(4u, 3u, i == 0)); } }
  else { var a = vec4u(A5); var b = vec4u(B5); var f = 0u; var h = 0u; if (k5[0] >= 2u) { let t = a.xyz; a = vec4u(b.xyz, a.w); b = vec4u(t, b.w); f = 3u; } if (w5[0] >= 2u) { let t = a.w; a.w = b.w; b.w = t; h = 3u; } put(32u, 6u); put(rot, 2u); for (var c = 0; c < 3; c++) { put(a[c] >> 1u, 7u); put(b[c] >> 1u, 7u); } put(a.w, 8u); put(b.w, 8u); for (var i = 0; i < 16; i++) { put(k5[i] ^ f, select(2u, 1u, i == 0)); } for (var i = 0; i < 16; i++) { put(w5[i] ^ h, select(2u, 1u, i == 0)); } }
  out[at.y + g.y * at.x + g.x] = bits;
}
