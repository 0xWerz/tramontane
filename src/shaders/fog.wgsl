@group(0) @binding(5) var farMap: texture_depth_2d;
// Half-resolution volumetric fog: marches the view ray and tests the shadow map, which is what makes the light shafts.
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var shadowMap: texture_depth_2d_array;
@group(0) @binding(3) var shadowCmp: sampler_comparison;
@group(0) @binding(4) var dst: texture_storage_2d<rgba16float, write>;
@group(0) @binding(8) var brief: texture_2d_array<f32>; // see brief.wgsl: it settles nearly every step, and only the rest need the full map
@group(0) @binding(9) var farBrief: texture_2d<f32>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) {
  let px = vec2f(g.xy) * 2. + 1.; let d = textureLoad(depth, vec2i(px), 0); let e = worldAt(px * F.size.zw, d) - F.cam.xyz; let far = min(length(e), 1100.); let dir = normalize(e);
  let mu = dot(dir, F.sun.xyz); let gg = .74; let phase = mix(.08, (1. - gg * gg) / (4. * PI * pow(1. + gg * gg - 2. * gg * mu, 1.5)), .8);
  let amb = max(F.sh[0].rgb, vec3f(0.)) * .9; var L = vec3f(0.); var T = 1.; let j = ign(vec2f(g.xy), 3.); let N = i32(F.q.w); var o: array<vec3f, 3>; var v: array<vec3f, 3>; for (var c = 0; c < 3; c++) { o[c] = (F.cascade[c] * vec4f(F.cam.xyz, 1.)).xyz; v[c] = (F.cascade[c] * vec4f(dir, 0.)).xyz; }
  for (var i = 0; i < N; i++) {
    let a = f32(i) / f32(N); let b = f32(i + 1) / f32(N); let t0 = far * a * a; let t1 = far * b * b; let p = F.cam.xyz + dir * mix(t0, t1, j); let ds = t1 - t0;
    let rho = F.sunColor.w * (exp(-max(p.y + 14., 0.) * .085) * mix(.2, 2.4, noise3(p * vec3f(.010, .05, .010) + vec3f(F.cam.w * .03, 0., F.cam.w * .02))) * 3.2 + .55);
    let t = mix(t0, t1, j); var s = 1.; for (var c = 0; c < 3; c++) { let q = o[c] + v[c] * t; if (all(abs(q.xy) < vec2f(.97))) { let uv = vec2f(q.x * .5 + .5, .5 - q.y * .5); if (c == 2) { let z = q.z + .0009; let b = textureLoad(farBrief, vec2i(uv * vec2f(textureDimensions(farBrief))), 0).xy; if (z < b.x) { s = 0.; } else if (z < b.y) { s = textureSampleCompareLevel(farMap, shadowCmp, uv, z); } } else { let z = q.z + .0004; let b = textureLoad(brief, vec2i(uv * 256.), mapOf(c), 0).xy; if (z < b.x) { s = 0.; } else if (z < b.y) { s = textureSampleCompareLevel(shadowMap, shadowCmp, uv, mapOf(c), z); } } break; } }
    let tr = exp(-rho * ds); L += T * (1. - tr) * (F.sunColor.rgb * phase * s + amb ); T *= tr;
  }
  textureStore(dst, g.xy, vec4f(L, T));
}
