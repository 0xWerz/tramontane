// Halves one face of the surroundings at a time, so rough surfaces can read a blurred version.
@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var dst: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let n = textureDimensions(dst); if (any(g.xy >= n)) { return; } let q = vec2i(g.xy) * 2; textureStore(dst, g.xy, (textureLoad(src, q, 0) + textureLoad(src, q + vec2i(1, 0), 0) + textureLoad(src, q + vec2i(0, 1), 0) + textureLoad(src, q + vec2i(1, 1), 0)) * .25); }
