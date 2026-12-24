/// How the land lies, worked out once when the world is loaded: how steep it is both ways, and how hollow (see hollow in geo.wgsl). The height map keeps four full numbers to a point; this keeps four halves, which the chip mixes by itself: one read instead of four, and instead of thirty-six for the hollow.
@group(0) @binding(0) var hgt: texture_2d<f32>;
@group(0) @binding(1) var lieO: texture_storage_2d<rgba16float, write>;
fn high(p: vec2f) -> f32 { let top = vec2i(textureDimensions(hgt)) - 1; let u = clamp(p, vec2f(0.), vec2f(top) - .001); let i = vec2i(floor(u)); let f = u - floor(u); return mix(mix(textureLoad(hgt, i, 0).x, textureLoad(hgt, i + vec2i(1, 0), 0).x, f.x), mix(textureLoad(hgt, i + vec2i(0, 1), 0).x, textureLoad(hgt, i + vec2i(1, 1), 0).x, f.x), f.y); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let n = textureDimensions(hgt); if (any(id.xy >= n)) { return; } let c = textureLoad(hgt, id.xy, 0); let p = vec2f(id.xy);
  let a = high(p + vec2f(3.5, 0.)) + high(p - vec2f(3.5, 0.)) + high(p + vec2f(0., 3.5)) + high(p - vec2f(0., 3.5)); let b = high(p + vec2f(9., 9.)) + high(p - vec2f(9., 9.)) + high(p + vec2f(-9., 9.)) + high(p + vec2f(9., -9.));
  textureStore(lieO, id.xy, vec4f(c.z, c.w, (a * .25 - c.x) * .100 + (b * .25 - c.x) * .0333, 0.));
}
