// Rebuilds the full picture from one drawn with fewer pixels. Each frame samples slightly different places inside its big pixels; over a few frames those samples land in every small pixel of the finished
// picture, which is remembered and carried along with whatever moves. In the spirit of Yang, Liu and Salvi, "A Survey of Temporal Antialiasing Techniques" (2020), and of FSR 2 (AMD, 2022).
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var vel: texture_2d<f32>;
@group(0) @binding(3) var was: texture_2d<f32>;
@group(0) @binding(4) var cur: texture_2d<f32>;
@group(0) @binding(5) var made: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var hist: texture_2d<f32>;
@group(0) @binding(7) var pre: texture_2d<f32>;
@group(0) @binding(8) var linS: sampler;
@group(0) @binding(9) var<uniform> K: array<vec4f, 8>;
@group(0) @binding(10) var wasMid: texture_2d<f32>;
@group(0) @binding(11) var wasWide: texture_2d<f32>;
@group(0) @binding(12) var madeMid: texture_storage_2d<rgba16float, write>;
@group(0) @binding(13) var madeWide: texture_storage_2d<rgba16float, write>;
@group(0) @binding(14) var mid: texture_2d<f32>;
@group(0) @binding(15) var wide: texture_2d<f32>;
@group(0) @binding(16) var tone: texture_storage_2d<rgba16float, write>;
@group(0) @binding(17) var toned: texture_2d<f32>;
/// The first picture, or the first after a cut to another place: nothing is remembered yet.
fn afresh() -> bool { return F.jitter.z < 1. || K[7].w > .5; }
fn enc(c: vec3f) -> vec3f { let t = c / (1. + lum(c)); return vec3f(dot(t, vec3f(.25, .5, .25)), dot(t, vec3f(.5, 0., -.5)), dot(t, vec3f(-.25, .5, -.25))); }
fn dec(y: vec3f) -> vec3f { let t = vec3f(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z); return max(t, vec3f(0.)) / max(1. - lum(t), 1e-3); }
/// What is remembered feeds itself, so a single number that is none (a division by nothing, somewhere, in one frame) would stay for good and drift about as a black hole. The greater and the lesser of it and a real number is a real number again, and the next frame puts it right.
fn sound(v: vec3f, lo: f32) -> vec3f { return min(max(v, vec3f(lo)), vec3f(1.)); }
fn seen(s: vec2i) -> vec3f { return enc(min(max(textureLoad(cur, s, 0).rgb, vec3f(0.)), vec3f(60000.))); }
/// For every drawn pixel: how the nearest thing around it moved (xy), how far away that is (z), and how much of what was here a frame ago can no longer be trusted (w).
/// And which colours are believable here: the average and the spread of the pixels around.
@compute @workgroup_size(8, 8) fn prep(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(F.size.xy) - 1; let q = vec2i(g.xy); if (any(q > mx)) { return; } var bd = -1.; var bp = q; var m1 = vec3f(0.); var m2 = vec3f(0.); var Y = array<f32, 9>();
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let s = clamp(q + vec2i(x, y), vec2i(0), mx); let d = textureLoad(depth, s, 0); if (d > bd) { bd = d; bp = s; } let c = seen(s); m1 += c; m2 += c * c; Y[(y + 1) * 3 + x + 1] = d; } }
  m1 /= 9.; var vr = max(m2 / 9. - m1 * m1, vec3f(0.));
  let clear = textureLoad(cur, q, 0).a; let spot = (vec2f(q) + .5) * F.size.zw; let uv = spot + vec2f(F.jitter.x, -F.jitter.y) * .5; var v = textureLoad(vel, bp, 0).xy; let w = F.prevViewProj * vec4f(worldAt(spot, bd), 1.); if (bd <= 0.) { v = uv - vec2f(w.x / w.w * .5 + .5, .5 - w.y / w.w * .5); }
  let z = min(F.jitter.w / max(bd, 1e-7), 60000.); let expect = min(z, w.w); var lost = 1.; let pu = uv - v; let wu = pu - F.up2.yz; var go = 1e3; var part = 0.;
  { let p = wu * F.size.xy - .5; let i = vec2i(floor(p)); let f = p - floor(p); for (var k = 0; k < 4; k++) { let o = vec2i(k & 1, k >> 1); let t = textureLoad(was, clamp(i + o, vec2i(0), mx), 0); if (mix(1. - f.x, f.x, f32(o.x)) * mix(1. - f.y, f.y, f32(o.y)) < .02) { continue; } lost = min(lost, smoothstep(K[1].x, K[1].x * 2., 1. - t.z / max(expect, .01))); let off = length((t.xy - v) * F.up.zw); go = min(go, off); part = max(part, off); } }
  let fast = length(v * F.up.zw); lost = max(lost, K[2].z * smoothstep(1.5, 6., go - .25 * fast)); if (any(pu < vec2f(0.)) || any(pu > vec2f(1.)) || afresh()) { lost = 1.; }
  // a thin line that was here a moment ago and is not now was most likely missed by this frame's samples: what is seen behind it has not really been uncovered
  let W1 = textureSampleLevel(wasWide, linS, wu, 0.); /* where one thing slides across another, as a trunk does past the sky while you drive, what it covered comes free, and holding on to anything there would leave a trail */ let W0 = vec4f(sound(W1.xyz, 0.), clamp(W1.w, 0., 1.)) * (1. - smoothstep(.4, 1.5, part)); let kept = W0.w * K[6].z; if (!afresh() && all(pu >= vec2f(0.)) && all(pu <= vec2f(1.))) { lost *= 1. - clamp(kept * 2., 0., 1.); }
  // has the light here changed? then only this frame's colours are believable; if not, anything seen lately may still be there, such as a wire or a blade of grass that falls between this frame's samples
  let sd = sqrt(vr); let M = sound(textureSampleLevel(wasMid, linS, wu, 0.).xyz, -1.); let S = max(sd, W0.xyz * K[3].w) + K[7].y; let dm = abs(m1 - M) / S; let news = max(smoothstep(K[3].y, K[3].z, max(dm.x, .7 * max(dm.y, dm.z))), lost);
  textureStore(madeMid, g.xy, vec4f(mix(M, m1, max(K[3].x * mix(K[5].z, 1., clamp(fast / K[4].z, 0., 1.)), news)), news)); 
  // something thinner than a drawn pixel, such as a power line, a twig or a fence wire: what lies on both sides of it is much further away. Only some frames hit such things, so they are remembered longer
  var thin = 0.; for (var k = 0; k < 4; k++) { if (Y[4] > K[6].x * max(Y[k], Y[8 - k])) { thin = 1.; } }
  // the spread seen in the last few frames counts too: when the samples miss a thin dark line, or a leaf that is only there in some frames, what is remembered of it is not wrong
  let spread = max(sd, W0.xyz * mix(K[6].y, K[6].y * .6, clamp(fast / 8., 0., 1.)) * (1. - news));
  textureStore(madeWide, g.xy, vec4f(spread, max(thin, kept * (1. - lost)))); 
  // a single drawn pixel of sky between needles, with the tree all round it: rebuilt it would be a white dot. It gives most of its light to its neighbours
  var walls = 0; for (var k = 0; k < 9; k++) { if (Y[k] > Y[4] * 1.25 + 1e-9) { walls++; } } var here = seen(q); if (walls >= 7) { here = mix(here, (m1 * 9. - here) / 8., .6); } textureStore(tone, g.xy, vec4f(here, 0.));
  textureStore(made, g.xy, vec4f(v, z, max(lost, (1. - clear) * K[1].y)));
}
fn history(uv: vec2f) -> vec4f { // a sharp cubic: keeps detail that plain bilinear would blur away
  let S = F.up.zw; let p = uv * S; let c = floor(p - .5) + .5; let f = p - c; let g = 1. - f; let C = K[2].w + K[7].z * 4. * f * g; // half way between two old pixels is where a move blurs most, so that is where it is sharpened most
  let w0 = -C * f * g * g; let w3 = -C * g * f * f; let w1 = 1. + f * f * ((2. - C) * f - (3. - C)); let w2 = 1. - w0 - w1 - w3;
  let w12 = w1 + w2; let t0 = (c - 1.) / S; let t3 = (c + 2.) / S; let t12 = (c + w2 / w12) / S; let m = textureSampleLevel(hist, linS, t12, 0.);
  let a = textureSampleLevel(hist, linS, vec2f(t12.x, t0.y), 0.).rgb; let b = textureSampleLevel(hist, linS, vec2f(t0.x, t12.y), 0.).rgb; let d = textureSampleLevel(hist, linS, vec2f(t3.x, t12.y), 0.).rgb; let e = textureSampleLevel(hist, linS, vec2f(t12.x, t3.y), 0.).rgb;
  let k = vec4f(w12.x * w0.y, w0.x * w12.y, w3.x * w12.y, w12.x * w3.y); let n = w12.x * w12.y; let r = (a * k.x + b * k.y + d * k.z + e * k.w + m.rgb * n) / (k.x + k.y + k.z + k.w + n);
  // at a hard edge a sharp cubic overshoots: a trunk against the sky would get a bright line beside it, and drag a whole ladder of them along. It never goes beyond what it was made from
  return vec4f(clamp(r, max(min(m.rgb, min(min(a, b), min(d, e))), vec3f(0.)), max(m.rgb, max(max(a, b), max(d, e)))), m.a);
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) {
  let D = F.up.zw; let q = vec2f(g.xy); if (any(q >= D)) { return; } let uv = (q + .5) / D; let mx = vec2i(F.size.xy) - 1; let J = vec2f(F.jitter.x, -F.jitter.y) * .5 * F.size.xy; let at = uv * F.size.xy - J; let b = vec2i(floor(at - .5));
  let P = textureLoad(pre, clamp(vec2i(floor(at)), vec2i(0), mx), 0); let pu = uv - P.xy; let past = history(pu); var H = past.a * (1. - P.w); if (any(pu < vec2f(0.)) || any(pu > vec2f(1.)) || afresh()) { H = 0.; }
  // the four drawn pixels round this spot, weighted by how close each one's sample point really was
  let sure = clamp(H * K[1].z, 0., 1.); let calm = 1. - clamp(length(P.xy * D) / K[4].z, 0., 1.); let beta = mix(K[0].y, mix(K[0].z, K[5].x, calm) / (F.up.x * F.up.x), sure); var c = vec3f(0.); var W = 0.;
  for (var y = 0; y <= 1; y++) { for (var x = 0; x <= 1; x++) { let s = b + vec2i(x, y); let t = textureLoad(toned, clamp(s, vec2i(0), mx), 0).rgb; let d = vec2f(s) + .5 - at; let w = exp(-dot(d, d) * beta) + 1e-5; c += t * w; W += w; } }
  c /= W; let mu = at * F.size.zw; let M = textureSampleLevel(mid, linS, mu, 0.); let m1 = M.xyz; let Q = textureSampleLevel(wide, linS, mu, 0.); let sd = Q.xyz; let hold = clamp(Q.w * 2., 0., 1.); let news = M.w * (1. - hold); var h = enc(past.rgb);
  // light and shade slide over things: the remembered picture is brought to today's local average, so its fine detail lives on in the new light instead of being thrown out with the old
  { let O = sound(textureSampleLevel(wasMid, linS, pu - F.up2.yz, 0.).xyz, -1.); h = mix(h, m1 + (h - O) * clamp((m1.x + .002) / (O.x + .002), .25, 4.), K[5].y); }
  H *= 1. - news * K[4].x; let e = sd * mix(K[2].y, K[0].x, news) + 1e-4; let o = h - m1; let k = max(max(abs(o.x / e.x), abs(o.y / e.y)), abs(o.z / e.z)); if (k > 1.) { h = m1 + o / k; H *= mix(1., 1. / k, K[1].w); }
  // what hardly moves on the screen is remembered for longer: a wire is only hit by a sample now and then. What rushes by is not, as each move blurs it a little
  let a = W / (W + H); let top = max(mix(K[0].w, K[4].y, calm), K[6].w * hold); textureStore(made, g.xy, vec4f(dec(mix(h, c, a)), min(H + W * mix(K[2].x, 1., sure), top)));
}
