// A light meter: reads a tiny version of the picture, weights the middle like a camera does, and eases the exposure towards it.
@group(0) @binding(1) var tiny: texture_2d<f32>;
@group(0) @binding(2) var<storage, read_write> ev: array<f32, 4>;
@group(0) @binding(3) var shadowMap: texture_depth_2d_array;
@group(0) @binding(4) var shadowCmp: sampler_comparison;
@group(0) @binding(5) var farMap: texture_depth_2d;
/// How much sun falls on one half of the windscreen: trees and walls flicker across it. The car's own shadow is in a map of its own and does not count here.
fn onPane(side: f32) -> f32 { var s = 0.; for (var i = 0; i < 4; i++) { let q = PANE + vec3f(side * (.12 + .11 * f32(i)), 0., 0.) + PANE_E * (f32((i * 3) % 4) * .13 - .2); let p = (vec4f(q - F.carInv[3].xyz, 0.) * F.carInv).xyz; let c = cascadeOf(p); if (c < 0) { s += .25; } else { s += shadowTap(p, c, vec2f(0.), .0004) * .25; } } return s; }
@compute @workgroup_size(1) fn main() {
  let n = vec2i(textureDimensions(tiny)); var s = 0.; var w = 0.; for (var y = 0; y < n.y; y++) { for (var x = 0; x < n.x; x++) { let q = (vec2f(f32(x), f32(y)) + .5) / vec2f(n) - vec2f(.5, .44); let k = exp(-dot(q, q) * 7.); s += log2(clamp(lum(textureLoad(tiny, vec2i(x, y), 0).rgb), .02, 12.)) * k; w += k; } }
  let goal = clamp(exp2((-.95 - s / w) * .46), .70, select(1.38, mix(1.38, 1.06, F.car.w), F.film.x > 0.)) /* a film leaves a night dark; whoever drives has to see */; if (ev[0] < .01 || F.jitter.z < 3.) { ev[0] = goal; } let up = goal > ev[0]; ev[0] += (goal - ev[0]) * (1. - exp(-F.fx2.y * select(2.2, 1.1, up))); ev[1] = s / w;
  if (length(F.cam.xyz - F.car.xyz) > 1.4) { ev[2] = -1.; } else { let k = 1. - exp(-F.fx2.y * 22.); let day = daylit(F.cam.xyz) * cloudShade(F.cam.xyz); let was = max(vec2f(ev[2], ev[3]), vec2f(0.)); ev[2] = mix(was.x, onPane(1.) * day, k); ev[3] = mix(was.y, onPane(-1.) * day, k); }
}
