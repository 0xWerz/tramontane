// For the modes below Maximum. Haze and ambient shade change slowly from one pixel to the next, except where one thing ends in front of another. So they are worked out for only some of the points, others in every frame,
// and here the points left out take theirs from the neighbours that are as far away as they are.
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var some: texture_2d<f32>;
@group(0) @binding(3) var dstF: texture_storage_2d<rgba16float, write>;
@group(0) @binding(4) var dstA: texture_storage_2d<rgba8unorm, write>;
/// How far off a point of the half-size picture is.
fn away(p: vec2i, most: f32) -> f32 { return min(F.jitter.w / max(textureLoad(depth, min(p * 2 + 1, vec2i(F.size.xy) - 1), 0), 1e-7), most); }
/// Haze, known for one point in every two by two. Each point took its steps at slightly shifted places (`ign`), and the shifts of nine neighbours together cover the whole step, so three by three are taken together, not just the nearest.
@compute @workgroup_size(8, 8) fn haze(@builtin(global_invocation_id) id: vec3u) {
  let g = vec2i(id.xy); let mx = vec2i(textureDimensions(some)) - 1; if (any(g >= vec2i(textureDimensions(dstF)))) { return; } let o = oneOf4(); let f = vec2f(g - o) * .5; let b = vec2i(floor(f + .5)); let z = away(g, 1100.); var s = vec4f(0.); var w = 0.;
  for (var y = -1; y < 2; y++) { for (var x = -1; x < 2; x++) { let c = b + vec2i(x, y); let e = clamp(1.5 - abs(vec2f(c) - f), vec2f(0.), vec2f(1.)); if (e.x * e.y <= 0.) { continue; } let q = clamp(c, vec2i(0), mx); let zq = away(q * 2 + o, 1100.); let r = abs(z - zq) / min(z, zq); let m = e.x * e.y / (.001 + r * r); /* squared, or eight wrong neighbours outvote the one that is right */ s += textureLoad(some, q, 0) * m; w += m; } }
  textureStore(dstF, g, s / w);
}
/// Ambient shade, known for every other point, like the black squares of a chessboard. Blurred over five by five as in aoblur.wgsl.
var<workgroup> near: array<vec2f, 144>;
@compute @workgroup_size(8, 8) fn shade(@builtin(global_invocation_id) id: vec3u, @builtin(workgroup_id) wg: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) li: u32) {
  let mx = vec2i(textureDimensions(dstA)) - 1; let o = vec2i(wg.xy) * 8 - 2; let odd = i32(F.jitter.z) & 1; for (var i = li; i < 144u; i += 64u) { let p = o + vec2i(i32(i % 12u), i32(i / 12u)); if (((p.x + p.y + odd) & 1) == 0) { let q = clamp(p, vec2i(0), mx); near[i] = select(vec2f(0., -1.), textureLoad(some, vec2i(q.x >> 1u, q.y), 0).xy, all(q == p)); } } workgroupBarrier();
  let g = vec2i(id.xy); if (any(g > mx)) { return; } let z0 = away(g, 60000.); let k0 = 1. / (z0 * .02 + .02); let c = l.y * 12u + l.x; var s = 0.; var w = 0.; let lead = u32((g.x + g.y + odd) & 1);
  for (var y = 0u; y < 5u; y++) { for (var x = (lead + y) & 1u; x < 5u; x += 2u) { let q = near[c + y * 12u + x]; if (q.y < 0.) { continue; } let k = exp(-abs(q.y - z0) * k0) + 1e-4; s += q.x * k; w += k; } }
  textureStore(dstA, g, vec4f(s / max(w, 1e-5)));
}
