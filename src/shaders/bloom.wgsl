@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var linS: sampler;
@group(0) @binding(2) var dst: texture_storage_2d<rgba16float, write>;
@group(0) @binding(3) var base: texture_2d<f32>;
@compute @workgroup_size(8, 8) fn down(@builtin(global_invocation_id) g: vec3u) {
  let s = 1. / vec2f(textureDimensions(dst)); let uv = (vec2f(g.xy) + .5) * s; var c = vec3f(0.); var w = 0.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let t = min(textureSampleLevel(src, linS, uv + vec2f(f32(x), f32(y)) * s * .75, 0.).rgb, vec3f(60.)); let k = f32((2 - abs(x)) * (2 - abs(y))) / (1. + dot(t, vec3f(.15))); c += t * k; w += k; } }
  textureStore(dst, g.xy, vec4f(c / w, 1.));
}
@compute @workgroup_size(8, 8) fn up(@builtin(global_invocation_id) g: vec3u) {
  let s = 1. / vec2f(textureDimensions(dst)); let uv = (vec2f(g.xy) + .5) * s; var c = vec3f(0.);
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { c += textureSampleLevel(src, linS, uv + vec2f(f32(x), f32(y)) * s * 1.6, 0.).rgb * f32((2 - abs(x)) * (2 - abs(y))) / 16.; } }
  textureStore(dst, g.xy, vec4f(mix(textureLoad(base, g.xy, 0).rgb, c, .62), 1.));
}
/// For the modes below Maximum: straight to a quarter of the size. Four reads halfway between pixels take in all sixteen that make up one. Bright spots are held back twice, as the two steps it replaces did: the light meter reads this too, and would darken the whole picture.
@compute @workgroup_size(8, 8) fn leap(@builtin(global_invocation_id) g: vec3u) { let big = vec2f(textureDimensions(src)); let s = 1. / big; var step = vec2f(2.); var at = vec2f(g.xy) * 4. + 2.; var n = 2; { let r = big / vec2f(textureDimensions(dst)); if (r.x > 4.5) { /* the finished picture is larger than the drawn one (rebuild.wgsl): nine reads, so that no small lamp falls between them */ n = 3; step = r / 3.; at = (vec2f(g.xy) + .5) * r; } } var c = vec3f(0.); var w = 0.; for (var k = 0; k < n * n; k++) { let t = min(textureSampleLevel(src, linS, (at + (vec2f(f32(k % n), f32(k / n)) - f32(n - 1) * .5) * step) * s, 0.).rgb, vec3f(60.)); let q0 = 1. / (1. + dot(t, vec3f(.15))); let q = q0 * q0; c += t * q; w += q; } textureStore(dst, g.xy, vec4f(c / w, 1.)); }
