// One-off start-up work: merge scan maps into texture arrays, build mips, prefilter the sky.
@group(0) @binding(0) var a: texture_2d<f32>;
@group(0) @binding(1) var b: texture_2d<f32>;
@group(0) @binding(2) var c: texture_2d<f32>;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
struct O { @location(0) c: vec4f, @location(1) n: vec4f };
@fragment fn merge(@builtin(position) p: vec4f) -> O { let q = vec2i(p.xy); let h = textureLoad(c, q, 0); return O(vec4f(textureLoad(a, q, 0).rgb, h.r), vec4f(textureLoad(b, q, 0).rgb, h.g)); }
@group(0) @binding(0) var ms: texture_2d<f32>;
@group(0) @binding(1) var mp: sampler;
@fragment fn grow(@builtin(position) p: vec4f) -> @location(0) vec4f { return textureSampleLevel(ms, mp, p.xy * .5 / vec2f(textureDimensions(ms)), 0.); }
@fragment fn mip(@builtin(position) p: vec4f) -> @location(0) vec4f { return textureSampleLevel(ms, mp, p.xy * 2. / vec2f(textureDimensions(ms)), 0.); }
@group(0) @binding(0) var es: texture_2d<f32>;
@group(0) @binding(1) var ep: sampler;
@group(0) @binding(2) var eo: texture_storage_2d<rgba16float, write>;
@group(0) @binding(3) var<uniform> ro: vec4f;
fn dirOf(u: vec2f) -> vec3f { let t = u.y * 3.14159265; let f = u.x * 6.2831853; return vec3f(sin(t) * cos(f), cos(t), sin(t) * sin(f)); }
fn uvOf(d: vec3f) -> vec2f { return vec2f(fract(atan2(d.z, d.x) / 6.2831853 + 1.), acos(clamp(d.y, -1., 1.)) / 3.14159265); }
@compute @workgroup_size(8, 8) fn prefilter(@builtin(global_invocation_id) g: vec3u) {
  let N = dirOf((vec2f(g.xy) + .5) / vec2f(textureDimensions(eo))); let up = select(vec3f(0., 1., 0.), vec3f(1., 0., 0.), abs(N.y) > .9); let T = normalize(cross(up, N)); let Bt = cross(N, T); let al = max(ro.x * ro.x, .0015); var s = vec3f(0.); var w = 0.; let n = u32(ro.y);
  for (var i = 0u; i < n; i++) { let e = vec2f((f32(i) + .5) / f32(n), f32(reverseBits(i)) * 2.3283064e-10); let ct = sqrt((1. - e.x) / (1. + (al * al - 1.) * e.x)); let st = sqrt(1. - ct * ct); let f = 6.2831853 * e.y; let H = T * (cos(f) * st) + Bt * (sin(f) * st) + N * ct; let L = reflect(-N, H); let k = dot(N, L); if (k > 0.) { s += min(textureSampleLevel(es, ep, uvOf(L), 0.).rgb, vec3f(14.)) * k; w += k; } }
  textureStore(eo, g.xy, vec4f(s / max(w, 1e-4), 1.));
}
