@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var dst: texture_storage_2d<rgba8unorm, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) {
  let mx = vec2i(textureDimensions(src)) - 1; let c = vec2i(g.xy); if (any(c > mx)) { return; } let z0 = textureLoad(src, c, 0).y; let k0 = 1. / (z0 * .02 + .02); var s = 0.; var w = 0.;
  for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) { let q = textureLoad(src, clamp(c + vec2i(x, y), vec2i(0), mx), 0).xy; let k = exp(-abs(q.y - z0) * k0) + 1e-4; s += q.x * k; w += k; } }
  textureStore(dst, g.xy, vec4f(s / w));
}
