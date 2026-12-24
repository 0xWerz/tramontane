@group(0) @binding(1) var src: texture_2d<f32>;
@group(0) @binding(2) var blm: texture_2d<f32>;
@group(0) @binding(3) var linS: sampler;
@group(0) @binding(4) var<storage, read> ev: array<f32, 4>;
@group(0) @binding(5) var depthT: texture_depth_2d;
@group(0) @binding(6) var velT: texture_2d<f32>;
@group(0) @binding(7) var dustT: texture_2d<f32>; // what lies on the windscreen (dust.wgsl)
/// The glow round bright things. It was made from the frame before this one, so it is fetched from where this spot of the picture was then; read in place, a white post at speed would trail a pale double of itself.
fn glow(uv: vec2f) -> vec3f { let sz = textureDimensions(depthT); let t = vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(sz)); let r = i32(sz.y / 110u); var at = t; var near = textureLoad(depthT, t, 0); /* beside a thing it is that thing's glow: go by whatever stands nearest around here */
  for (var k = 0; k < 4; k++) { let q = clamp(t + vec2i(select(-r, r, (k & 1) > 0), select(-r, r, k > 1)), vec2i(0), vec2i(sz) - 1); let d = textureLoad(depthT, q, 0); if (d > near && d < .02) { near = d; at = q; } }
  var pu = uv - textureLoad(velT, at, 0).xy; if (near <= 0.) { let w = F.prevViewProj * vec4f(worldAt(uv, 0.), 1.); pu = vec2f(w.x / w.w * .5 + .5, .5 - w.y / w.w * .5); } return textureSampleLevel(blm, linS, pu, 0.).rgb; }
/// hot: where on the screen the exhaust's gas can bend anything, and how far from there (both in heights of the picture); see below.
struct Shown { @builtin(position) at: vec4f, @location(0) @interpolate(flat) hot: vec3f };
@vertex fn vs(@builtin(vertex_index) i: u32) -> Shown {
  var hot = vec3f(0.); if (F.warm.w > .02) { let c = F.viewProjNJ * vec4f(F.warm.xyz + vec3f(0., .42, 0.), 1.); if (c.w > 2.6) { let n = c.xy / c.w; let t = n / F.proj.xy; hot = vec3f((n.x * .5 + .5) * F.size.x / F.size.y, .5 - n.y * .5, 1.3 / (c.w - 1.3) * F.proj.y * .5 * (1. + dot(t, t))); } else if (c.w > -1.3) { hot.z = 99.; } }
  return Shown(vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.), hot); }
/// How much of the blurred picture is laid over the sharp one. Less in the modes that leave out the blur's finest step, which mixes in some of the sharp picture itself. Set when the shader is built, so that Maximum's is the same as ever.
override SOFT: f32 = .05; override LEAN: bool = false;
/// Set where there is no rain and the camera is not inside the car: then the shader can do without all that goes on on the windscreen, and is a third as long.
override CLEAR: bool = false;
fn agx(c: vec3f) -> vec3f { // AgX: bright light desaturates the way film does, instead of clipping to neon
  let m = mat3x3f(.842479, .0423282, .0423756, .0784336, .878469, .0784336, .0792237, .0791661, .879143); let x = clamp((log2(max(m * c, vec3f(1e-10))) + 12.47393) / 16.5, vec3f(0.), vec3f(1.)); let x2 = x * x; let x4 = x2 * x2;
  var y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232; let l = lum(y); y = pow(max(y, vec3f(0.)), vec3f(1.40)); y = mix(vec3f(lum(y)), y, 1.30); /* the contrast of a printed photograph: shade goes properly dark, light keeps its colour */
  let i = mat3x3f(1.19687900, -.05289685, -.05297163, -.09802088, 1.15190313, -.09804345, -.09902974, -.09896118, 1.15107367); return clamp(i * y, vec3f(0.), vec3f(1.));
}
/// Rain on the windscreen, seen from the driver's seat. A drop on glass is a small fat lens: it shows the whole scene in front of the car, upside down and squeezed, with a dark rim where the light is bent
/// too far to get out and a bright fleck of sky (Rousseau, Jolivet and Ghazanfarpour, "Realistic Real-Time Rain Rendering", 2006). Small beads sit and swell until they run; bigger drops creep down the glass
/// at rest and are driven up it by the air once the car is moving. The drops are fixed to the glass, not to the picture, so they stay put when you look round.
/// Returns how far to look aside for this pixel (xy), how much the rim darkens it (z) and how much sky glints off it (w).
/// Where a look from the driver's seat goes through the windscreen: metres to the left and up along the glass, how far away that is (0 if it does not go through), how squarely it does.
/// The numbers in capitals are the present car's own glass and wipers (wipers.ts); they are written in above this file.
fn pane(d: vec3f, dist: f32) -> vec4f {
  let ec = (F.carInv * vec4f(F.cam.xyz, 1.)).xyz; let D = dot(PANE - ec, PANE_N); if (ec.z > .15 || abs(ec.x) > .78 || length(F.cam.xyz - F.car.xyz) > 1.4 || dist < 1.3 || D < .02) { return vec4f(0.); }
  let dc = (F.carInv * vec4f(d, 0.)).xyz; let dn = dot(PANE_N, dc); if (dn < .12) { return vec4f(0.); } var t = D / dn; var g = vec2f(0.);
  for (var k = 0; k < 3; k++) { let q = ec + dc * t - PANE; g = vec2f(q.x, dot(q, PANE_E)); let u = min(g.x * g.x, .6); t = max(D + BOW0 + BOW.x * u + BOW.y * g.y + BOW.z * g.y * g.y + BOW.w * u * g.y, .02) / dn; } return vec4f(g, t, dn);
}
/// A drop on the glass that the lens is not focused on: a faint round spot, the light of the drop spread over a disc wider by `b`. How much it darkens what is behind it, and how much light it adds.
fn haze(d: f32, r: f32, b: f32) -> vec2f { if (r <= 0. || b < .0008) { return vec2f(0.); } let w = r + b; let k = smoothstep(w, w - min(b, r) * .7 - .0002, d); let q = r / w; return vec2f(k * q, k * q * q * .22); }
fn onGlass(uv: vec2f, d: vec3f, dist: f32) -> vec4f {
  let at = pane(d, dist); if (at.z <= 0.) { return vec4f(0., 0., 1., 0.); } let t = at.z; let g = at.xy;
  let edge = smoothstep(PANE_X.y + .10, PANE_X.y - .02, abs(g.x)) * smoothstep(PANE_Y.x - .02, PANE_Y.x + .04, g.y) * smoothstep(PANE_Y.y + .08, PANE_Y.y - .02, g.y); if (edge <= 0.) { return vec4f(0., 0., 1., 0.); } let sweep = wiped(g); let grown = smoothstep(.04, .85, sweep); let scale = F.proj.y * .5 / t; var o = vec2f(0.); var rr = 0.; var best = 0.; let cg = select(0., F.film.y * abs(1. / F.film.x - 1. / t) * t / F.proj.y, F.film.x > 0.); var fog = vec2f(0.);
  // beads: one to a square of glass, each swelling for a while and then gone
  { let q = g / .011; let ce = floor(q); let h = hash3(vec3f(ce, 1.)); let h2 = hash3(vec3f(ce, 5.)); let life = fract(F.cam.w * (.03 + .06 * h2) + h * 9.); let r = (.0012 + .0030 * h * h) * smoothstep(0., .35, life) * grown * step(h2, .25 + .6 * F.shock.z); let c0 = (ce + .28 + .44 * vec2f(hash3(vec3f(ce, 9.)), hash3(vec3f(ce, 13.)))) * .011; let v = g - c0; fog += haze(length(v), r, min(cg, .0055)); if (length(v) < r) { o = v; rr = r; best = 1.; } }
  // runners: a fat drop to each strip of glass, crawling down at rest, blown up the glass at speed, with a wet trail of small beads behind it
  { let cw = .034; let col = floor(g.x / cw); let h = hash3(vec3f(col, 2., 7.)); let h2 = hash3(vec3f(col, 6., 3.)); let sp = mix(-.035, .42, smoothstep(9., 32., F.fx2.w)) * (.6 + .8 * h2); let ph = F.cam.w * sp / .9 + h * 13.; let gone = floor(ph); let y = PANE_Y.x + fract(ph) * (PANE_Y.y - PANE_Y.x); let hx = hash3(vec3f(col, gone, 11.)); let x0 = (col + .25 + .5 * hx + .08 * sin(y * 55. + h * 20.)) * cw; let r = .0042 * (.7 + .6 * hx) * grown * step(hx, .35 + .5 * F.shock.z);
    let v = g - vec2f(x0, y); fog += haze(length(v * vec2f(1., .8)), r, min(cg, .012)); if (length(v * vec2f(1., .8)) < r) { o = v * vec2f(1., .8); rr = r; best = 1.; } else if (r > 0. && abs(v.x) < r * .45 && v.y * sign(sp) < 0. && abs(v.y) < .16) { let bead = fract(v.y / .012 + h); let w = g - vec2f(x0, y + (floor(v.y / .012 + h) + .5 - h) * .012); if (length(w) < r * .42 * (1. - abs(v.y) / .16) && best < .5) { o = w; rr = r * .42; best = 1.; } } }
  if (cg > .0008) { fog *= edge; return vec4f(0., 0., 1. - min(fog.x, .5) * .45, min(fog.y, .6)); }
  if (best < .5) { return vec4f(0., 0., 1., 0.); } let nn = o / rr; let l2 = dot(nn, nn); let lens = -nn * rr * scale * 3.2 * sqrt(max(1. - l2 * .6, 0.)); return vec4f(lens.x * F.size.y / F.size.x * -1., lens.y * -1., (mix(1., mix(1., .42, smoothstep(-.25, .95, nn.y)) * mix(1., .72, smoothstep(.72, 1., l2)), edge)), (smoothstep(.14, 0., length(nn - vec2f(-.35, .45))) + .20 * smoothstep(.05, -.85, nn.y) * smoothstep(1., .8, l2)) * edge); /* a drop shows the world upside down: the dark road in its upper half, the sky in its lower */
}
/// Breath on the inside of the windscreen, 0 to 1. Two people in a wet car on a cold night: it grows in from the corners and along the top, thick where the glass is coldest, and the heater keeps two fans of it clear above the dash.
/// Moving air outside cools the glass, so it never goes away altogether; its edge creeps in and out over minutes.
fn breath(d: vec3f, dist: f32) -> f32 {
  let at = pane(d, dist); if (at.z <= 0.) { return 0.; } let g = at.xy; let up = (g.y - PANE_Y.x - .13) / (PANE_Y.y - PANE_Y.x - .15); /* from the dash to the roof */ let s = clamp((g.y - PANE_Y.x) / (PANE_Y.y - PANE_Y.x), 0., 1.) * 2.; let half = mix(mix(PANE_X.x, PANE_X.y, sqrt(min(s, 1.))), PANE_X.z, max(s - 1., 0.)); let side = abs(g.x) / (half - .02);
  let inside = smoothstep(half + .02, half, abs(g.x)) * smoothstep(PANE_Y.x - .01, PANE_Y.x + .02, g.y) * smoothstep(PANE_Y.y + .03, PANE_Y.y, g.y); if (inside <= 0.) { return 0.; }
  let n = noise3(vec3f(g * 5., F.cam.w * .012)) * .6 + noise3(vec3f(g * 17., 3. + F.cam.w * .02)) * .28 + noise3(vec3f(g * 61., 7.)) * .12;
  let fans = max(exp(-pow(abs((g.x - .36) / (.17 + .22 * up)), 2.)), exp(-pow(abs((g.x + .36) / (.17 + .22 * up)), 2.))) * smoothstep(1.05, .35, up); let cold = pow(side, 3.6) * 1.05 + smoothstep(.52, 1.05, up) * .80 + smoothstep(.20, -.02, up) * .40;
  return inside * smoothstep(.32, .98, cold * (1. - .80 * fans) + (n - .5) * .70) * smoothstep(.05, .5, F.shock.z) * mix(.42, .80, F.car.w);
}
/// The glass itself, dry as well as wet. Dust lies on the outside, thin where the wipers go and streaked by their blades, thick beyond their reach with a ridge where they drop it; on the inside there is the haze every windscreen has, wiped by hand once
/// and long ago. It throws light mostly onwards, so it hardly shows with the sun behind and lights up as you drive towards it (Henyey and Greenstein's lobe).
/// Returns the light it adds (rgb) and how much of what is behind it still comes through (w).
fn grime(uv: vec2f, d: vec3f, dist: f32) -> vec4f {
  let none = vec4f(0., 0., 0., 1.); let at = pane(d, 1e5); if (at.z <= 0. || dist < at.z + .03) { return none; } let g = at.xy;
  let t = textureSampleLevel(dustT, linS, leaf(g), 0.); let on = t.b; if (on <= .004) { return none; } let out = t.r * 5. * (1. - .85 * smoothstep(0., .3, F.shock.z)) /* rain washes it off */; let film = t.g;
  let tau = (out + film) * .0125 * on / max(at.w, .3); let L = F.sun.xyz; let mu = dot(d, L); let lobe = .72 * .3276 / pow(1.6724 - 1.64 * mu, 1.5) + .28 * .75 / pow(1.25 - mu, 1.5); /* g = .82 and .5 */ let up = (vec4f(PANE_N, 0.) * F.carInv).xyz; let sun = F.sunColor.rgb * mix(ev[3], ev[2], smoothstep(-.35, .35, g.x)) * smoothstep(-.05, .25, dot(up, L));
  var add = sun * tau * lobe * .25 /* 1 / 4 pi of the lobe, and pi that sunColor is short of */ + irr(up) * tau * .45 + glow(uv) * tau * 1.3;
  // the top of the dash, black and matt, lies in the glass as a faint veil: the more the flatter one looks through it
  add += (irr(up) * .035 + sun * .03 * max(L.y, 0.)) * min(2. * (.04 + .96 * pow(1. - at.w, 5.)), .5) * on; return vec4f(add, 1. - tau * .8);
}
@fragment fn fs(i: Shown) -> @location(0) vec4f { let fp = i.at;
  let res = vec2f(textureDimensions(src)); var uv = fp.xy / vec2f(F.splits.w, F.splits.w * F.size.y / F.size.x); if (F.up.x < 1.) { uv = fp.xy / F.up.zw; }
  var glass = vec4f(0., 0., 1., 0.); if (!CLEAR && F.shock.z > .01) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; glass = onGlass(uv, normalize(e), select(length(e), 1e5, dz == 0.)); uv = clamp(uv + glass.xy, vec2f(.002), vec2f(.998)); }
  // hot gas from the exhaust bends the light of whatever is behind it
  let aside = uv * vec2f(F.size.x / F.size.y, 1.) - i.hot.xy; if (dot(aside, aside) < i.hot.z * i.hot.z) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; let L = select(length(e), 1e5, dz == 0.); let d = normalize(e); let a = F.warm.xyz - F.cam.xyz; let t = dot(a, d); let off = a - d * t; let up = -off.y; let wide = .13 + .30 * max(up, 0.); let k = F.warm.w * exp(-dot(off.xz, off.xz) / (wide * wide)) * smoothstep(-.16, .02, up) * smoothstep(1.0, .15, up) * smoothstep(t - .12, t + .10, L) * step(.3, t); if (k > .004) { let n = vec3f(off.x * 19. + off.z * 19., up * 13. - F.cam.w * 6.5, F.cam.w * 1.3); uv += (vec2f(noise3(n), noise3(n * 1.7 + 11.)) - .5) * k * .0062 / max(t, .6) * vec2f(F.size.y / F.size.x, 1.) * 2.2; } }
  let r = uv - .5; var c = vec3f(0.);
  // No motion blur: every frame is shown as sharp as it was drawn, with a light unsharp mask for what temporal filtering softens.
  c = textureSampleLevel(src, linS, uv, 0.).rgb; let dx = vec2f(1., 0.) / res; let dy = vec2f(0., 1.) / res; let n0 = textureSampleLevel(src, linS, uv + dy, 0.).rgb; let n1 = textureSampleLevel(src, linS, uv - dy, 0.).rgb; let n2 = textureSampleLevel(src, linS, uv + dx, 0.).rgb; let n3 = textureSampleLevel(src, linS, uv - dx, 0.).rgb;
  let lo = min(c, min(min(n0, n1), min(n2, n3))); let hi = max(c, max(max(n0, n1), max(n2, n3))); if (F.up.x < 1.) { c = clamp(c + (c - (n0 + n1 + n2 + n3) * .25) * F.up2.x, lo * .86, hi * 1.12); } else { c = clamp(c + (c - (n0 + n1 + n2 + n3) * .25) * .55, lo * .86, hi * 1.12); }
  if (!CLEAR && ev[2] >= 0.) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; let k = grime(uv, normalize(e), select(length(e), 1e5, dz == 0.)); c = c * k.w + k.rgb; }
  if (!CLEAR && F.shock.z > .01) { let dz = textureLoad(depthT, vec2i(clamp(uv, vec2f(0.), vec2f(.9999)) * vec2f(textureDimensions(depthT))), 0); let e = worldAt(uv, dz) - F.cam.xyz; let seat = (F.carInv * vec4f(F.cam.xyz, 1.)).z < .15 && length(F.cam.xyz - F.car.xyz) < 1.4; { let far = select(length(e), 1e5, dz == 0.); let to = normalize(e); let near = select(0., 2.2, seat); if (LEAN) { c += rainFew(to, far, near); } else { c += rainIn(to, far, near); } c += rainLit(to, far, near); } if (seat) { let b = breath(normalize(e), select(length(e), 1e5, dz == 0.)); if (b > .004) { /* what is behind it melts into a glow */ c = mix(c, glow(uv) * .90 + irr(vec3f(0., 1., 0.)) * .34, b); } } c = c * glass.z + irr(vec3f(0., 1., 0.)) * 2.4 * glass.w; }
  let round = glow(uv); c = mix(c, round, SOFT) * F.fx.w * ev[0]; if (F.car.w > .01) { /* at night a wall in the headlamps is thousands of times brighter than the hills. Whoever printed the film would hold such a patch back a little by hand, so that the stone still shows (local exposure) */ let much = lum(round) * F.fx.w * ev[0]; c *= mix(1., pow(max(much / .55, 1.), -.42), F.car.w); } c *= mix(1., smoothstep(1.05, .25, length(r * vec2f(1.05, 1.))), .55);
  c *= vec3f(F.look.z, 1., F.look.w); // the camera's white balance
  // Night: in the dark the eye's rods take over. They see no colour, they are most sensitive to blue-green, and what they see reads as bluish (Thompson et al., "A Spatial Post-Processing Algorithm for Images of Night Scenes", 2002). Bright things, lamps and whatever the headlights reach, keep their colour.
  if (F.car.w > .01) { c = mix(c, dot(c, vec3f(.06, .60, .34)) * vec3f(.78, .92, 1.22), F.car.w * smoothstep(.5, .03, lum(c)) * .82); }
  c = agx(c);
  c = mix(c, c * vec3f(.96, 1., 1.04), (1. - smoothstep(0., .45, lum(c))) * .5); c = mix(c, vec3f(lum(c)) * vec3f(1.02, 1., .94), F.fx.z * .72);
  let gr = hash3(vec3f(fp.xy, F.jitter.z % 97.)) - .5; return vec4f(c + gr * .014 * (1. - lum(c) * .6), 1.);
}
