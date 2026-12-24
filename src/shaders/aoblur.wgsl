@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var dst: texture_storage_2d<rgba8unorm, write>;
/// This group of 8 by 8 and two more all round, read once and shared: every pixel looks at 25.
var<workgroup> near: array<vec2f, 144>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u, @builtin(workgroup_id) wg: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) li: u32) {
  let mx = vec2i(textureDimensions(src)) - 1; let o = vec2i(wg.xy) * 8 - 2; for (var i = li; i < 144u; i += 64u) { near[i] = textureLoad(src, clamp(o + vec2i(i32(i % 12u), i32(i / 12u)), vec2i(0), mx), 0).xy; } workgroupBarrier();
  if (any(vec2i(g.xy) > mx)) { return; } let c = l.y * 12u + l.x; let z0 = near[c + 26u].y; let k0 = 1. / (z0 * .02 + .02); var s = 0.; var w = 0.;
  for (var y = 0u; y < 5u; y++) { for (var x = 0u; x < 5u; x++) { let q = near[c + y * 12u + x]; let k = exp(-abs(q.y - z0) * k0) + 1e-4; s += q.x * k; w += k; } }
  textureStore(dst, g.xy, vec4f(s / w));
}
