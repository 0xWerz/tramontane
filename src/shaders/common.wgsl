struct Frame {
  viewProj: mat4x4f, viewProjNJ: mat4x4f, prevViewProj: mat4x4f, invViewProj: mat4x4f, view: mat4x4f, cascade: array<mat4x4f, 3>,
  cam: vec4f, sun: vec4f, sunColor: vec4f, size: vec4f, jitter: vec4f, proj: vec4f, fx: vec4f, splits: vec4f, sh: array<vec4f, 9>, shock: vec4f, fx2: vec4f, car: vec4f, carInv: mat4x4f, probe: vec4f, paint: vec4f, wear: vec4f, dents: array<vec4f, 8>, dyn: mat4x4f, dyn2: mat4x4f, rivalInv: mat4x4f, rival: vec4f, q: vec4f, q2: vec4f, more: vec4f, box: vec4f, box2: vec4f,
}; // cam.w time | sun.w unused | sunColor.w fog density | jitter.z frame, .w near | fx: wetness, flash, hurt, exposure | splits: cascade radii
// wear: mud, dust, which shadow maps are showing | dyn: the car's own shadow map, dyn2 and rivalInv: the same for the other car in a race, rival.w: 1 if there is one | dents: where on the car (its own space), how deep
// q: grass thickness, where grass ends, shadow samples, fog steps | q2: ambient shading directions, mirror reflections, 1 when the sky has been relit, where grass starts to thin
// more: headlamps on (0 to 1), lamps lit in windows, how far the leaves have turned (below zero: how fresh the spring green is), how bare the trees are
// box, box2: the only part of each car's own shadow map that can have anything in it, as seen from a point that may look as far as the sun's soft edge reaches: left, top, right, bottom
// shock: revs, how wet the ground is, how hard it rains, how bright the stars are | fx2: brake lights, dt, wind, speed | car: position, how far night has fallen
@group(0) @binding(0) var<uniform> F: Frame;
const PI = 3.14159265;
const HALF = 9.; // half the width of the road, as in track.ts
fn hash3(p: vec3f) -> f32 { var q = fract(p * .1031); q += dot(q, q.zyx + 31.32); return fract((q.x + q.y) * q.z); }
fn noise3(p: vec3f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f);
  let a = mix(mix(hash3(i), hash3(i + vec3f(1, 0, 0)), u.x), mix(hash3(i + vec3f(0, 1, 0)), hash3(i + vec3f(1, 1, 0)), u.x), u.y);
  let b = mix(mix(hash3(i + vec3f(0, 0, 1)), hash3(i + vec3f(1, 0, 1)), u.x), mix(hash3(i + vec3f(0, 1, 1)), hash3(i + vec3f(1, 1, 1)), u.x), u.y);
  return mix(a, b, u.z);
}
fn fbm(p: vec3f) -> f32 { return noise3(p) * .53 + noise3(p * 2.03 + 7.) * .27 + noise3(p * 4.1 + 3.) * .2; }
/// Interleaved gradient noise, shifted each frame so temporal AA averages it away.
fn ign(px: vec2f, k: f32) -> f32 { let q = px + 5.588238 * ((F.jitter.z + k * 17.) % 64.); return fract(52.9829189 * fract(dot(q, vec2f(.06711056, .00583715)))); }
fn octEnc(n: vec3f) -> vec2f { let p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z)); let s = select(vec2f(-1.), vec2f(1.), p >= vec2f(0.)); return select((1. - abs(p.yx)) * s, p, n.z >= 0.); }
fn octDec(e: vec2f) -> vec3f { var v = vec3f(e, 1. - abs(e.x) - abs(e.y)); let t = max(-v.z, 0.); v.x += select(t, -t, v.x >= 0.); v.y += select(t, -t, v.y >= 0.); return normalize(v); }
fn worldAt(uv: vec2f, d: f32) -> vec3f { let h = F.invViewProj * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., max(d, 1e-7), 1.); return h.xyz / h.w; }
fn viewAt(uv: vec2f, d: f32) -> vec3f { let z = F.jitter.w / max(d, 1e-7); let n = vec2f(uv.x * 2. - 1., 1. - uv.y * 2.) + F.proj.zw; return vec3f(n * z / F.proj.xy, -z); }
fn envUv(d: vec3f) -> vec2f { return vec2f(fract(atan2(d.z, d.x) / (2. * PI) + 1.), acos(clamp(d.y, -1., 1.)) / PI); }
fn irr(n: vec3f) -> vec3f { let s = F.sh; let c = max(s[0].rgb + s[1].rgb * n.y + s[2].rgb * n.z + s[3].rgb * n.x + s[4].rgb * n.x * n.y + s[5].rgb * n.y * n.z + s[6].rgb * (3. * n.z * n.z - 1.) + s[7].rgb * n.x * n.z + s[8].rgb * (n.x * n.x - n.y * n.y), vec3f(0.)); return mix(vec3f(dot(c, vec3f(.2126, .7152, .0722))), c, .80) * vec3f(1.03, 1., .97); }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }

/// The year turning. Only what is green changes: in autumn it goes yellow and then rust, a patch of wood at a time; by winter what is left is straw and brown; in spring the green is fresh.
fn season(c: vec3f, p: vec2f) -> vec3f { let t = F.more.z; let b = F.more.w; if (abs(t) + b < .01) { return c; } let l = lum(c); let green = clamp((c.g - max(c.r * .92, c.b)) * 16., 0., 1.); if (t < 0.) { return mix(c, c * vec3f(.86, 1.08, .80), -t * green); }
  let n = noise3(vec3f(p * .013, 5.)); var o = mix(c, l * mix(vec3f(2.3, 1.45, .30), vec3f(2.0, .86, .26), n), t * green * (.5 + .5 * n)); return mix(o, l * vec3f(1.38, 1.14, .72), b * green * .85); }
/// Wind as a travelling wave plus gusts; every plant and blade leans with the same field.
fn wind(p: vec3f) -> vec2f { let t = F.cam.w; let g = noise3(vec3f(p.xz * .022 - vec2f(t * .55, t * .3), t * .05)); let r = noise3(vec3f(p.xz * .35 - vec2f(t * 2.1, t * 1.2), t * .4)) - .5; return vec2f(.86, .5) * (g * g * 1.5 + r * .55) * F.fx2.z; }
