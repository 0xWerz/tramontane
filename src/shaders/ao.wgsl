// Ground-truth ambient occlusion at half resolution, then a depth-aware blur.
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var gN: texture_2d<f32>;
@group(0) @binding(3) var outAo: texture_storage_2d<rgba16float, write>;
fn P(px: vec2f) -> vec3f { let q = clamp(px, vec2f(0.), F.size.xy - 1.); return viewAt((floor(q) + .5) * F.size.zw, textureLoad(depth, vec2i(q), 0)); }
fn shade(g: vec2u) -> vec2f {
  let px = vec2f(g.xy) * 2. + 1.; let d = textureLoad(depth, vec2i(px), 0); if (d == 0.) { return vec2f(1., 60000.); }
  let p = P(px); let V = normalize(-p); let gn = textureLoad(gN, vec2i(px), 0).xyz; var N = normalize((F.view * vec4f(octDec(gn.xy), 0.)).xyz); if (gn.z > 19.5 && gn.z < 27.5) { N = V; } /* hair: that is the way the strand runs, not a surface */
  /* close by, inside the car, less far: the ceiling had a dark ring round every head */ let R = clamp(max(-p.z * .06, min(-p.z * .30, .6)), .16, 4.); let rpx = clamp(R * F.proj.y * .5 * F.size.y / -p.z, 6., 130.); let j1 = ign(vec2f(g.xy), 0.); let j2 = ign(vec2f(g.yx) + 31., 1.); var vis = 0.;
  let SL = i32(F.q2.x); for (var s = 0; s < SL; s++) {
    let ph = (f32(s) + j1) / f32(SL) * PI; let o = vec2f(cos(ph), sin(ph)); let dv = vec3f(o, 0.); let od = dv - dot(dv, V) * V; let ax = normalize(cross(od, V));
    let pn = N - ax * dot(N, ax); let pl = max(length(pn), 1e-4); let cn = clamp(dot(pn, V) / pl, 0., 1.); let n = sign(dot(od, pn)) * acos(cn);
    for (var e = 0; e < 2; e++) {
      let sg = f32(e) * 2. - 1.; var ch = -1.;
      for (var i = 0; i < 5; i++) { var t = (f32(i) + j2) / 5.; t *= t; let q = P(px + o * vec2f(1., -1.) * sg * max(t * rpx, 1.5 + f32(i))) - p; let l = length(q); /* and what stands well in front of a place does not close it off */ ch = max(ch, mix(-1., dot(q, V) / max(l, 1e-4), clamp(1.3 - l / R, 0., 1.) * mix(smoothstep(.34, .10, q.z), 1., smoothstep(2., 4., -p.z)))); }
      let h = n + clamp(sg * acos(ch) - n, -PI / 2., PI / 2.); vis += pl * (cn + 2. * h * sin(n) - cos(2. * h - n)) * .25;
    }
  }
  return vec2f(clamp(vis / f32(SL), 0., 1.), min(-p.z, 60000.));
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { textureStore(outAo, g.xy, vec4f(shade(g.xy), 0., 0.)); }
/// Every other point, like the black squares of a chessboard, and the white ones in the next frame. fill.wgsl does the rest.
@compute @workgroup_size(8, 8) fn few(@builtin(global_invocation_id) g: vec3u) { textureStore(outAo, g.xy, vec4f(shade(vec2u(g.x * 2u + ((g.y + u32(F.jitter.z)) & 1u), g.y)), 0., 0.)); }
