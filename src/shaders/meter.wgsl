// A light meter: reads a tiny version of the picture, weights the middle like a camera does, and eases the exposure towards it.
@group(0) @binding(1) var tiny: texture_2d<f32>;
@group(0) @binding(2) var<storage, read_write> ev: array<f32, 4>;
@compute @workgroup_size(1) fn main() {
  let n = vec2i(textureDimensions(tiny)); var s = 0.; var w = 0.; for (var y = 0; y < n.y; y++) { for (var x = 0; x < n.x; x++) { let q = (vec2f(f32(x), f32(y)) + .5) / vec2f(n) - vec2f(.5, .44); let k = exp(-dot(q, q) * 7.); s += log2(clamp(lum(textureLoad(tiny, vec2i(x, y), 0).rgb), .02, 12.)) * k; w += k; } }
  let goal = clamp(exp2((-.95 - s / w) * .46), .70, 1.38); if (ev[0] < .01 || F.jitter.z < 3.) { ev[0] = goal; } let up = goal > ev[0]; ev[0] += (goal - ev[0]) * (1. - exp(-F.fx2.y * select(2.2, 1.1, up))); ev[1] = s / w;
}
