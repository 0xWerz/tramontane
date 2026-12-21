@group(0) @binding(1) var cur: texture_2d<f32>;
@group(0) @binding(2) var hist: texture_2d<f32>;
@group(0) @binding(3) var vel: texture_2d<f32>;
@group(0) @binding(4) var depth: texture_depth_2d;
@group(0) @binding(5) var linS: sampler;
@group(0) @binding(6) var dst: texture_storage_2d<rgba16float, write>;
fn enc(c: vec3f) -> vec3f { let t = c / (1. + lum(c)); return vec3f(dot(t, vec3f(.25, .5, .25)), dot(t, vec3f(.5, 0., -.5)), dot(t, vec3f(-.25, .5, -.25))); }
fn dec(y: vec3f) -> vec3f { let t = vec3f(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z); return max(t, vec3f(0.)) / max(1. - lum(t), 1e-3); }
fn history(uv: vec2f) -> vec3f { // Catmull-Rom: keeps texture detail that plain bilinear would blur away
  let p = uv * F.size.xy; let c = floor(p - .5) + .5; let f = p - c; let w0 = f * (-.5 + f * (1. - .5 * f)); let w1 = 1. + f * f * (-2.5 + 1.5 * f); let w2 = f * (.5 + f * (2. - 1.5 * f)); let w3 = f * f * (-.5 + .5 * f);
  let w12 = w1 + w2; let t0 = (c - 1.) * F.size.zw; let t3 = (c + 2.) * F.size.zw; let t12 = (c + w2 / w12) * F.size.zw; var r = vec4f(0.);
  r += vec4f(textureSampleLevel(hist, linS, vec2f(t12.x, t0.y), 0.).rgb, 1.) * w12.x * w0.y; r += vec4f(textureSampleLevel(hist, linS, vec2f(t0.x, t12.y), 0.).rgb, 1.) * w0.x * w12.y; r += vec4f(textureSampleLevel(hist, linS, t12, 0.).rgb, 1.) * w12.x * w12.y;
  r += vec4f(textureSampleLevel(hist, linS, vec2f(t3.x, t12.y), 0.).rgb, 1.) * w3.x * w12.y; r += vec4f(textureSampleLevel(hist, linS, vec2f(t12.x, t3.y), 0.).rgb, 1.) * w12.x * w3.y; return max(r.rgb / r.a, vec3f(0.));
}
/// The colours and depths of this group of 8 by 8 pixels and the ring round it. Every pixel looks at its eight neighbours, so read one by one each would be fetched and converted nine times over.
var<workgroup> near: array<vec4f, 100>;
fn spot(i: u32, o: vec2i, mx: vec2i) -> vec2i { return clamp(o + vec2i(i32(i % 10u), i32(i / 10u)), vec2i(0), mx); }
fn fetch(i: u32, o: vec2i, mx: vec2i) { let s = spot(i, o, mx); near[i] = vec4f(enc(textureLoad(cur, s, 0).rgb), textureLoad(depth, s, 0)); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u, @builtin(workgroup_id) wg: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) li: u32) {
  let mx = vec2i(F.size.xy) - 1; let o = vec2i(wg.xy) * 8 - 1; fetch(li, o, mx); if (li < 36u) { fetch(li + 64u, o, mx); } workgroupBarrier();
  let q = vec2i(g.xy); if (any(q > mx)) { return; } let uv = (vec2f(g.xy) + .5) * F.size.zw; var m1 = vec3f(0.); var m2 = vec3f(0.); var bd = -1.; var bi = 0u; let c0 = l.y * 10u + l.x;
  for (var y = 0u; y < 3u; y++) { for (var x = 0u; x < 3u; x++) { let i = c0 + y * 10u + x; let c = near[i]; m1 += c.rgb; m2 += c.rgb * c.rgb; if (c.a > bd) { bd = c.a; bi = i; } } } let ctr = near[c0 + 11u].rgb; let bp = spot(bi, o, mx);
  var v = textureLoad(vel, bp, 0).xy; if (bd <= 0.) { let w = F.prevViewProj * vec4f(worldAt(uv, 0.), 1.); v = uv - vec2f(w.x / w.w * .5 + .5, .5 - w.y / w.w * .5); }
  let pu = uv - v; m1 /= 9.; let sd = sqrt(max(m2 / 9. - m1 * m1, vec3f(0.))); var h = enc(history(pu)); let e = sd * 1.15 + 1e-4; let dh = h - m1; let k = max(max(abs(dh.x / e.x), abs(dh.y / e.y)), abs(dh.z / e.z)); if (k > 1.) { h = m1 + dh / k; }
  var a = mix(.07, .2, clamp(length(v * F.size.xy) * .02, 0., 1.)); if (any(pu < vec2f(0.)) || any(pu > vec2f(1.)) || F.jitter.z < 2. || F.fx.y > .5) { a = 1.; }
  // Alpha remembers how fast each pixel was moving. Road that was hidden under the car last frame carries the car's speed, not the road's, so its history is thrown away.
  let sv = length(v * F.size.xy); let hv = textureSampleLevel(hist, linS, pu, 0.).a; a = mix(a, 1., smoothstep(2.5, 9., (sv - hv) - .35 * sv));
  textureStore(dst, g.xy, vec4f(dec(mix(h, ctr, a)), sv));
}
