@group(0) @binding(1) var src: texture_2d<f32>;
@group(0) @binding(2) var blm: texture_2d<f32>;
@group(0) @binding(3) var linS: sampler;
@group(0) @binding(4) var<storage, read> ev: array<f32, 4>;
@group(0) @binding(5) var depthT: texture_depth_2d;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
/// How much of the blurred picture is laid over the sharp one. Less in the modes that leave out the blur's finest step, which mixes in some of the sharp picture itself. Set when the shader is built, so that Maximum's is the same as ever.
override SOFT: f32 = .05; override LEAN: bool = false;
fn agx(c: vec3f) -> vec3f { // AgX: bright light desaturates the way film does, instead of clipping to neon
  let m = mat3x3f(.842479, .0423282, .0423756, .0784336, .878469, .0784336, .0792237, .0791661, .879143); let x = clamp((log2(max(m * c, vec3f(1e-10))) + 12.47393) / 16.5, vec3f(0.), vec3f(1.)); let x2 = x * x; let x4 = x2 * x2;
  var y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232; let l = lum(y); y = pow(max(y, vec3f(0.)), vec3f(1.40)); y = mix(vec3f(lum(y)), y, 1.30); /* the contrast of a printed photograph: shade goes properly dark, light keeps its colour */
  let i = mat3x3f(1.19687900, -.05289685, -.05297163, -.09802088, 1.15190313, -.09804345, -.09902974, -.09896118, 1.15107367); return clamp(i * y, vec3f(0.), vec3f(1.));
}
/// Rain on the windscreen, seen from the driver's seat. A drop on glass is a small fat lens: it shows the whole scene in front of the car, upside down and squeezed, with a dark rim where the light is bent
/// too far to get out and a bright fleck of sky (Rousseau, Jolivet and Ghazanfarpour, "Realistic Real-Time Rain Rendering", 2006). Small beads sit and swell until they run; bigger drops creep down the glass
/// at rest and are driven up it by the air once the car is moving. The drops are fixed to the glass, not to the picture, so they stay put when you look round.
/// Returns how far to look aside for this pixel (xy), how much the rim darkens it (z) and how much sky glints off it (w).
fn onGlass(uv: vec2f, d: vec3f, dist: f32) -> vec4f {
  let ec = (F.carInv * vec4f(F.cam.xyz, 1.)).xyz; if (ec.z > .15 || length(F.cam.xyz - F.car.xyz) > 1.4 || dist < 1.3) { return vec4f(0., 0., 1., 0.); }
  let dc = (F.carInv * vec4f(d, 0.)).xyz; let n = vec3f(0., .82, .57); let dn = dot(n, dc); if (dn < .12) { return vec4f(0., 0., 1., 0.); } let t = .353 / dn; let X = dc * t; let g = vec2f(X.x, dot(X - vec3f(0., 0., .62), vec3f(0., .57, -.82)));
  let edge = smoothstep(.80, .66, abs(g.x)) * smoothstep(-.30, -.22, g.y) * smoothstep(.62, .5, g.y); if (edge <= 0.) { return vec4f(0., 0., 1., 0.); } let scale = F.proj.y * .5 / t; var o = vec2f(0.); var rr = 0.; var best = 0.;
  // beads: one to a square of glass, each swelling for a while and then gone
  { let q = g / .011; let ce = floor(q); let h = hash3(vec3f(ce, 1.)); let h2 = hash3(vec3f(ce, 5.)); let life = fract(F.cam.w * (.03 + .06 * h2) + h * 9.); let r = (.0012 + .0030 * h * h) * smoothstep(0., .35, life) * step(h2, .25 + .6 * F.shock.z); let c0 = (ce + .28 + .44 * vec2f(hash3(vec3f(ce, 9.)), hash3(vec3f(ce, 13.)))) * .011; let v = g - c0; if (length(v) < r) { o = v; rr = r; best = 1.; } }
  // runners: a fat drop to each strip of glass, crawling down at rest, blown up the glass at speed, with a wet trail of small beads behind it
  { let cw = .034; let col = floor(g.x / cw); let h = hash3(vec3f(col, 2., 7.)); let h2 = hash3(vec3f(col, 6., 3.)); let sp = mix(-.035, .42, smoothstep(9., 32., F.fx2.w)) * (.6 + .8 * h2); let ph = F.cam.w * sp / .9 + h * 13.; let gone = floor(ph); let y = (fract(ph) - .28) * .9; let hx = hash3(vec3f(col, gone, 11.)); let x0 = (col + .25 + .5 * hx + .08 * sin(y * 55. + h * 20.)) * cw; let r = .0042 * (.7 + .6 * hx) * step(hx, .35 + .5 * F.shock.z);
    let v = g - vec2f(x0, y); if (length(v * vec2f(1., .8)) < r) { o = v * vec2f(1., .8); rr = r; best = 1.; } else if (r > 0. && abs(v.x) < r * .45 && v.y * sign(sp) < 0. && abs(v.y) < .16) { let bead = fract(v.y / .012 + h); let w = g - vec2f(x0, y + (floor(v.y / .012 + h) + .5 - h) * .012); if (length(w) < r * .42 * (1. - abs(v.y) / .16) && best < .5) { o = w; rr = r * .42; best = 1.; } } }
  if (best < .5) { return vec4f(0., 0., 1., 0.); } let nn = o / rr; let l2 = dot(nn, nn); let lens = -nn * rr * scale * 3.2 * sqrt(max(1. - l2 * .6, 0.)); return vec4f(lens.x * F.size.y / F.size.x * -1., lens.y * -1., mix(1., .35, smoothstep(.55, 1., l2)) * edge + (1. - edge), smoothstep(.12, 0., length(nn - vec2f(-.35, .45))) * edge);
}
@fragment fn fs(@builtin(position) fp: vec4f) -> @location(0) vec4f {
  let res = vec2f(textureDimensions(src)); var uv = fp.xy / vec2f(F.splits.w, F.splits.w * F.size.y / F.size.x); 
  var glass = vec4f(0., 0., 1., 0.); if (F.shock.z > .01) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; glass = onGlass(uv, normalize(e), select(length(e), 1e5, dz == 0.)); uv = clamp(uv + glass.xy, vec2f(.002), vec2f(.998)); }
  // hot gas from the exhaust bends the light of whatever is behind it
  if (F.warm.w > .02) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; let L = select(length(e), 1e5, dz == 0.); let d = normalize(e); let a = F.warm.xyz - F.cam.xyz; let t = dot(a, d); let off = a - d * t; let up = -off.y; let wide = .13 + .30 * max(up, 0.); let k = F.warm.w * exp(-dot(off.xz, off.xz) / (wide * wide)) * smoothstep(-.16, .02, up) * smoothstep(1.0, .15, up) * smoothstep(t - .12, t + .10, L) * step(.3, t); if (k > .004) { let n = vec3f(off.x * 19. + off.z * 19., up * 13. - F.cam.w * 6.5, F.cam.w * 1.3); uv += (vec2f(noise3(n), noise3(n * 1.7 + 11.)) - .5) * k * .0062 / max(t, .6) * vec2f(F.size.y / F.size.x, 1.) * 2.2; } }
  let r = uv - .5; var c = vec3f(0.);
  // No motion blur: every frame is shown as sharp as it was drawn, with a light unsharp mask for what temporal filtering softens.
  c = textureSampleLevel(src, linS, uv, 0.).rgb; let dx = vec2f(1., 0.) / res; let dy = vec2f(0., 1.) / res; let n0 = textureSampleLevel(src, linS, uv + dy, 0.).rgb; let n1 = textureSampleLevel(src, linS, uv - dy, 0.).rgb; let n2 = textureSampleLevel(src, linS, uv + dx, 0.).rgb; let n3 = textureSampleLevel(src, linS, uv - dx, 0.).rgb;
  let lo = min(c, min(min(n0, n1), min(n2, n3))); let hi = max(c, max(max(n0, n1), max(n2, n3))); c = clamp(c + (c - (n0 + n1 + n2 + n3) * .25) * .55, lo * .86, hi * 1.12);
  if (F.shock.z > .01) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; let seat = (F.carInv * vec4f(F.cam.xyz, 1.)).z < .15 && length(F.cam.xyz - F.car.xyz) < 1.4; let far = select(length(e), 1e5, dz == 0.); let near = select(0., 2.2, seat); if (LEAN) { c += rainFew(normalize(e), far, near); } else { c += rainIn(normalize(e), far, near); } c = c * glass.z + irr(vec3f(0., 1., 0.)) * 2.4 * glass.w; }
  c = mix(c, textureSampleLevel(blm, linS, uv, 0.).rgb, SOFT) * F.fx.w * ev[0]; c *= mix(1., smoothstep(1.05, .25, length(r * vec2f(1.05, 1.))), .55);
  c *= vec3f(F.look.z, 1., F.look.w); // the camera's white balance
  // Night: in the dark the eye's rods take over. They see no colour, they are most sensitive to blue-green, and what they see reads as bluish (Thompson et al., "A Spatial Post-Processing Algorithm for Images of Night Scenes", 2002). Bright things, lamps and whatever the headlights reach, keep their colour.
  if (F.car.w > .01) { c = mix(c, dot(c, vec3f(.06, .60, .34)) * vec3f(.78, .92, 1.22), F.car.w * smoothstep(.5, .03, lum(c)) * .82); }
  c = agx(c);
  c = mix(c, c * vec3f(.96, 1., 1.04), (1. - smoothstep(0., .45, lum(c))) * .5); c = mix(c, vec3f(lum(c)) * vec3f(1.02, 1., .94), F.fx.z * .72);
  let gr = hash3(vec3f(fp.xy, F.jitter.z % 97.)) - .5; return vec4f(c + gr * .014 * (1. - lum(c) * .6), 1.);
}
