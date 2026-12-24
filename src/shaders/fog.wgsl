@group(0) @binding(5) var farMap: texture_depth_2d;
// Half-resolution volumetric fog: marches the view ray and tests the shadow map, which is what makes the light shafts.
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var shadowMap: texture_depth_2d_array;
@group(0) @binding(3) var shadowCmp: sampler_comparison;
@group(0) @binding(4) var dst: texture_storage_2d<rgba16float, write>;
/// How thick the mist is at a spot: it lies in the low ground, in banks that drift.
fn mist(p: vec3f) -> f32 { return F.sunColor.w * (exp(-max(p.y + 14., 0.) * .085) * mix(.2, 2.4, noise3(p * vec3f(.010, .05, .010) + vec3f(F.cam.w * .03, 0., F.cam.w * .02))) * 3.2 + .55); }
/// The light one step of a beam sends to the eye. o, v: the view ray as the car sees it.
fn beamAt(inv: mat4x4f, o: vec3f, v: vec3f, dir: vec3f, t: f32) -> f32 { let q = o + v * t; let p = F.cam.xyz + dir * t; var I = 0.; for (var k = 0; k < 2; k++) { let on = select(inv[0].w, inv[1].w, k == 1); if (on <= 0.) { continue; } let l = q - LAMP * vec3f(select(-1., 1., k == 1), 1., 1.); let d2 = max(dot(l, l), .02); let n = l / sqrt(d2); let mu = dot(v, -n); let ph = mix(.09, .4512 / (4. * PI * pow(1.5476 - 1.48 * mu, 1.5)), .7); let wide = exp(-dot(n.xy, n.xy) * 9.) * step(0., n.z); I += (lampAt(q, k) * exp(-n.y * n.y * 14.) * smoothstep(.0, .35, n.z) + 2600. * .045 * wide / d2) * ph * on; } let low = bankAt(p); return min(I, 60.) * (mist(p) + low) * exp(-low * (t + length(q - vec3f(0., LAMP.y, LAMP.z)))); }
fn burn(b: f32) -> vec3f { let s = b * mix(.55, .16, F.shock.z); /* rain washes the air clean: what is lit in a downpour is the drops, not the mist */ return s / (1. + s * 30.) * HOT; /* film gives way slowly where the mist burns out round a lamp */ }
fn glow(inv: mat4x4f, dir: vec3f, far: f32, j: f32, lean: bool) -> vec3f {
  let o = (inv * vec4f(F.cam.xyz, 1.)).xyz; let v = (inv * vec4f(dir, 0.)).xyz; var a = 0.; var b = min(far, 95.); let z0 = LAMP.z + .05; if (abs(v.z) > 1e-4) { let t = (z0 - o.z) / v.z; if (v.z > 0.) { a = max(a, t); } else { b = min(b, t); } } else if (o.z < z0) { return vec3f(0.); } if (b <= a) { return vec3f(0.); }
  /* most of the steps go where the ray passes nearest to the lamps */ let near = clamp(dot(vec3f(0., LAMP.y, LAMP.z) - o, v), a, b); let d0 = max(length(o + v * near - vec3f(0., LAMP.y, LAMP.z)), .25); let A = atan((a - near) / d0); let B = atan((b - near) / d0); var s = 0.;
  if (!lean) { for (var i = 0; i < 20; i++) { let t = near + d0 * tan(mix(A, B, (f32(i) + j) / 20.)); s += beamAt(inv, o, v, dir, t) * ((B - A) / 20. * (d0 + (t - near) * (t - near) / d0)); } return burn(s); }
  /* A dipped lamp is brightest in a thin sheet just under its cut-off, which kicks up on one side, and steps spread evenly miss it more often than not: that shows as a pattern of dots. Seen from the lamp the ray only ever rises or only ever falls, so where it enters and leaves the sheet is known. Half of the twelve steps are spread over the whole ray and half over the sheet, fewer the less of it there is */
  let y0 = o.y - LAMP.y; let zl = o.z - LAMP.z; let ra = (y0 + v.y * a) / (zl + v.z * a); let rb = (y0 + v.y * b) / (zl + v.z * b); let top = select(.003, .088, min(o.x + v.x * a, o.x + v.x * b) < LAMP.x); /* the kick, if the ray comes to that side at all */ var c = vec2f(A, B);
  for (var k = 0; k < 2; k++) { let r = clamp(select(top, -.06, (k == 0) == (rb > ra)), min(ra, rb), max(ra, rb)); let den = v.y - r * v.z; if (abs(den) > 1e-6) { c[k] = atan((clamp((r * zl - y0) / den, a, b) - near) / d0); } } let all = max(B - A, 1e-5); let sheet = max(c.y - c.x, 0.); let some = .5 * min(sheet / .03, 1.); let thin = (1. - some) / all; /* how many of the steps fall on a radian outside the sheet, and inside */ let thick = thin + select(0., some / sheet, sheet > 1e-5); let u0 = thin * (c.x - A); let u1 = u0 + thick * sheet;
  for (var i = 0; i < 12; i++) { let u = (f32(i) + j) / 12.; let mid = u >= u0 && u < u1; let th = select(select(c.y + (u - u1) / thin, A + u / thin, u < u0), c.x + (u - u0) / thick, mid); let t = near + d0 * tan(min(th, B)); s += beamAt(inv, o, v, dir, t) / (12. * select(thin, thick, mid)) * (d0 + (t - near) * (t - near) / d0); }
  return burn(s);
}
/// Looking into a headlamp: light scattered inside the eye lays a veil round the lamp that falls off with the square of the angle (Stiles and Holladay; Vos, "On the cause of disability glare", 2003). Nothing of it is left when something stands in front of the lamp.
fn dazzle(inv: mat4x4f, dir: vec3f) -> vec3f {
  let o = (inv * vec4f(F.cam.xyz, 1.)).xyz; if (o.z < LAMP.z) { return vec3f(0.); } var s = 0.;
  for (var k = 0; k < 2; k++) { let on = select(inv[0].w, inv[1].w, k == 1); if (on <= 0.) { continue; }
    let l = LAMP * vec3f(select(-1., 1., k == 1), 1., 1.); let w = (vec4f(l + vec3f(0., 0., .05) - inv[3].xyz, 0.) * inv).xyz; let to = w - F.cam.xyz; let d2 = dot(to, to); let c = dot(dir, to) / sqrt(d2); if (c < .8) { continue; }
    let q = F.viewProj * vec4f(w, 1.); let uv = vec2f(q.x / q.w * .5 + .5, .5 - q.y / q.w * .5); if (q.w <= 0. || any(uv <= vec2f(0.)) || any(uv >= vec2f(1.))) { continue; }
    var open = 0.; let r = .05 * F.size.y / q.w; for (var i = 0; i < 5; i++) { let at = uv * F.size.xy + vec2f(f32(i % 3) - 1., f32(i / 2) - 1.) * r; open += .2 * step(q.w - .4, F.jitter.w / max(textureLoad(depth, vec2i(clamp(at, vec2f(0.), F.size.xy - 1.)), 0), 1e-7)); }
    let n = normalize(o - l); let E = lampAt(o, k) + 90. * smoothstep(0., .5, n.z) / d2; let a = 2. * (1. - c); s += on * open * E / (1. + E * 28.) /* a camera's glass scatters less than an eye, and is stopped down for a lamp this near */ * 6.5e-5 / pow(a + 3e-5 + .0012 / d2, 1.16) * exp(-a * 9.); /* no edge anywhere: a glow with a rim round it is a drawn one */ }
  return min(s, 40.) * mix(HOT * vec3f(1., .92, .80), HOT, smoothstep(.0, .05, s));
}
@group(0) @binding(9) var brief: texture_2d<f32>; // see brief.wgsl: it settles nearly every step, and only the rest need the full map
/// Does the sun reach this step? The spot is given in all three maps; the finest one that holds it decides. Written out, not as a loop over an array: that is much quicker.
fn sunAt(a: vec3f, b: vec3f, c: vec3f) -> f32 {
  var q = a; var m = 0; if (!all(abs(a.xy) < vec2f(.97))) { q = b; m = 1; if (!all(abs(b.xy) < vec2f(.97))) { q = c; m = 2; if (!all(abs(c.xy) < vec2f(.97))) { return 1.; } } } let uv = vec2f(q.x * .5 + .5, .5 - q.y * .5);
  if (m == 2) { let z = q.z + .0009; let r = textureLoad(brief, vec2i(uv * VALLEY), 0).xy; if (z < r.x) { return 0.; } if (z < r.y) { return textureSampleCompareLevel(farMap, shadowCmp, uv, z); } return 1.; }
  let k = mapOf(m); let z = q.z + .0004; let r = textureLoad(brief, vec2i(uv * 256.) + vec2i(256 * k, i32(VALLEY.y)), 0).xy; if (z < r.x) { return 0.; } if (z < r.y) { return textureSampleCompareLevel(shadowMap, shadowCmp, uv, k, z); } return 1.;
}
fn air(px: vec2f, j: f32, lean: bool) -> vec4f {
  let d = textureLoad(depth, vec2i(px), 0); let e = worldAt(px * F.size.zw, d) - F.cam.xyz; let far = min(length(e), 1100.); let dir = normalize(e);
  let mu = dot(dir, F.sun.xyz); let gg = .66; let phase = mix(.08, (1. - gg * gg) / (4. * PI * pow(1. + gg * gg - 2. * gg * mu, 1.5)), .55);
  let amb = max(F.sh[0].rgb, vec3f(0.)) * .9; var L = vec3f(0.); var T = 1.; let N = i32(F.q.w); let eye = vec4f(F.cam.xyz, 1.); let way = vec4f(dir, 0.); let o0 = (F.cascade[0] * eye).xyz; let v0 = (F.cascade[0] * way).xyz; let o1 = (F.cascade[1] * eye).xyz; let v1 = (F.cascade[1] * way).xyz; let o2 = (F.cascade[2] * eye).xyz; let v2 = (F.cascade[2] * way).xyz;
  for (var i = 0; i < N; i++) {
    let a = f32(i) / f32(N); let b = f32(i + 1) / f32(N); let t0 = far * a * a; let t1 = far * b * b; let p = F.cam.xyz + dir * mix(t0, t1, j); let ds = t1 - t0;
    let low = bankAt(p); let along = dot(p.xz, vec2f(.8645, .5026)); let rho = mist(p) + low + .00065 * F.storm.z * (1. - F.shock.z) * smoothstep(250., 900., min(F.storm.x - along, along - F.storm.y)); let again = .055 * exp(-.35 * bankOver(p)) * step(1e-6, low); /* inside a fog light has been scattered so often that it comes from everywhere */
    let t = mix(t0, t1, j); let s = sunAt(o0 + v0 * t, o1 + v1 * t, o2 + v2 * t);
    let tr = exp(-rho * ds); L += T * (1. - tr) * (F.sunColor.rgb * (phase * s * cloudShade(p) + again) + amb * daylit(p)); T *= tr;
  }
  // The glow round each fixed lamp. How much of its light the air along the whole line of sight sends this way can be summed exactly (Sun et al., "A Practical Analytic Single Scattering Model", 2005, without the dimming on the way).
  if (HW > 1500.) { for (var i = 0; i < 8; i++) { let l = F.lamps[i * 2]; if (l.w <= 0.) { break; } if (F.lamps[i * 2 + 1].w > .5) { continue; } let v = F.cam.xyz - l.xyz; let b = dot(v, dir); let d = sqrt(max(dot(v, v) - b * b, .01)); if (d > l.w * .8) { continue; } let sum = (atan((far + b) / d) - atan(b / d)) / d; let near = l.xyz + v - dir * b; L += F.lamps[i * 2 + 1].rgb * sum * (mist(l.xyz) + bankAt(l.xyz) + .004 * F.shock.z) * .0796 * smoothstep(l.w * .8, 0., d); } }
  // The headlamps' own beams, standing in the mist: marched apart, in the short stretch of air in front of the car, because close to the lamp the light falls away faster than the long steps above could follow
  if (F.more.x > .01) { L += (glow(F.carInv, dir, far, j, lean) + dazzle(F.carInv, dir)) * F.more.x; if (F.rival.w > 0.) { L += (glow(F.rivalInv, dir, far, j, lean) + dazzle(F.rivalInv, dir)) * F.more.x; } }
  // The lighthouse: two pencils of light, a hand wide at the lens and some metres wide a hundred metres out. The light they send sideways out of the air is thick where the beam is thin and where one looks along it; a line of sight that passes close by sums a bell curve, which has an exact answer
  if (F.beam.w > .002) { let all = length(e); let away = F.cam.xyz - F.beam.xyz; let q = dot(dir, away); for (var s = -1.; s < 2.; s += 2.) { let A = normalize(vec3f(F.beam2.x * s, .006, F.beam2.y * s)); let b = dot(dir, A); let c = dot(A, away); let den = max(1. - b * b, 1e-4); let r = (c - b * q) / den; let t = (b * c - q) / den; if (r < -4. || t < -4.) { continue; }
    let w = .55 + .030 * max(r, 0.); let gap = length(away + dir * t - A * r); let slant = max(sqrt(den), .06); let g2 = .55; let sent = (1. - g2 * g2) / pow(1. + g2 * g2 + 2. * g2 * b, 1.5); L += vec3f(1., .83, .56) * F.beam.w * .050 / (w * slant) * exp(-gap * gap / (w * w)) * sent * exp(-(max(r, 0.) + max(t, 0.)) * .0011) * smoothstep(-.8, .8, r) * smoothstep(-w / slant, w / slant, all - t) * smoothstep(-2., 2., t); } }
  return vec4f(L, T);
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { textureStore(dst, g.xy, air(vec2f(g.xy) * 2. + 1., ign(vec2f(g.xy), 3.), false)); }
/// One point in four, another one each frame. fill.wgsl does the rest.
@compute @workgroup_size(8, 8) fn few(@builtin(global_invocation_id) g: vec3u) { textureStore(dst, g.xy, air(min(vec2f(vec2i(g.xy) * 2 + oneOf4()) * 2. + 1., F.size.xy - 1.), ign(vec2f(g.xy), 3.), true)); }
