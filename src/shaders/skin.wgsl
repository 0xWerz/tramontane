/// Light in skin. It goes in, wanders about under the surface and comes out somewhere else: red up to a centimetre away, green a few millimetres, blue hardly at all. It is why a shadow on a face has a soft, warm edge and why skin never looks like painted plastic.
/// The light that reached each point (without the skin's own colour, and without the shine, which never went in) is gathered from its surroundings on the skin, as much from each distance as real skin sends there: Burley's profile (Christensen and Burley, "Approximate Reflectance Profiles for Efficient Subsurface Scattering", 2015),
/// with the samples laid where that profile has its weight (Golubev, "Efficient Screen-Space Subsurface Scattering Using Burley's Normalized Diffusion in Real-Time", 2018). How far each colour travels was measured on real skin (Jensen et al., 2001).
struct U { size: vec4f, k: vec4f /* pixels to a metre one metre away, near plane, picture number, samples */, box: vec4f /* where the faces are, pixels */ };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var lit: texture_2d<f32>; // the light pass; its alpha is 2 and more on skin: 2 plus how bright the shine is
@group(0) @binding(2) var gA: texture_2d<f32>;
@group(0) @binding(3) var depth: texture_depth_2d;
@group(0) @binding(4) var dst: texture_storage_2d<rgba16float, write>;
const D = vec3f(.00108, .00044, .00022); // metres: measured skin sends red almost twice as far, but that was a bare forearm; on a face at arm's length it looks like wax
fn ign(px: vec2f, k: f32) -> f32 { let q = px + 5.588238 * ((u.k.z + k * 17.) % 64.); return fract(52.9829189 * fract(dot(q, vec2f(.06711056, .00583715)))); }
fn colour(q: vec2i) -> vec3f { let a = textureLoad(gA, q, 0).rgb; return max(a * a, vec3f(.012)); }
fn sent(r: f32, d: vec3f) -> vec3f { return (exp(-r / d) + exp(-r / (3. * d))) / (d * r); }
@compute @workgroup_size(8, 8) fn scatter(@builtin(global_invocation_id) g: vec3u) {
  let q = vec2i(u.box.xy) + vec2i(g.xy); if (any(q >= vec2i(u.box.zw))) { return; } let c = textureLoad(lit, q, 0); if (c.a < 1.99) { textureStore(dst, q, vec4f(0.)); return; }
  let z = u.k.y / max(textureLoad(depth, q, 0), 1e-7); let px = u.k.x / z; let s = min(c.a - 2., max(max(c.r, c.g), c.b)); let own = colour(q); let here = max(c.rgb - s, vec3f(0.)) / own; if (px * D.x < .12) { textureStore(dst, q, vec4f(c.rgb, 1.)); return; }
  var sum = here * .02; var w = vec3f(.02); let n = i32(u.k.w); let a = ign(vec2f(q), 1.) * 6.283185; let j = ign(vec2f(q), 7.); let hi = vec2i(u.size.xy) - 1;
  for (var i = 0; i < n; i++) {
    let v = 1. - min((f32(i) + j) / f32(n), .985); let e = 1. + 4. * v * (2. * v + sqrt(1. + 4. * v * v)); let m = pow(e, -1. / 3.); let r = max(3. * log((1. + e * m * m + m) / (4. * v)) * D.x, 2e-5); let t = f32(i) * 2.399963 + a;
    let o = clamp(vec2i(floor(vec2f(q) + .5 + vec2f(cos(t), sin(t)) * r * px)), vec2i(0), hi); let k = textureLoad(lit, o, 0); if (k.a < 1.99) { continue; } let dz = u.k.y / max(textureLoad(depth, o, 0), 1e-7) - z; let far = sqrt(r * r + dz * dz);
    let f = sent(far, D) / sent(r, D).x; sum += max(k.rgb - min(k.a - 2., max(max(k.r, k.g), k.b)), vec3f(0.)) / colour(o) * f; w += f; }
  textureStore(dst, q, vec4f(sum / w * own + s, 1.)); }
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
@group(0) @binding(5) var soft: texture_2d<f32>;
@fragment fn fs(@builtin(position) at: vec4f) -> @location(0) vec4f { let c = textureLoad(soft, vec2i(at.xy), 0); if (c.a < .5) { discard; } return c; }
