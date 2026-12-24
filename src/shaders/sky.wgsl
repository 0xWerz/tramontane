// The sky at any hour. Its far hills and woods come from one sky photograph, relit; the air is worked out. The clear air is worked out twice, for the sun where the photograph has it and for the sun (and moon) where they are now;
// which tells how much brighter or dimmer, bluer or redder, the light on that land has become.
struct SkyU { sun: vec4f, sunI: vec4f, moon: vec4f, moonI: vec4f, refSun: vec4f, land: vec4f, deck: vec4f, disc: vec4f, misc: vec4f, refE: vec4f };
// moonI.w: how much of the moon is lit | land.rgb: sun and moon light falling straight on level ground now, refE.rgb: the same in the photograph, land.w: cloud cover | deck.rgb: cloud colour, .w: stars | disc.rgb: the sun's disc, .w: the moon's | misc: time, 1 = for measuring light only, 1/size
@group(0) @binding(0) var<uniform> U: SkyU;
@group(0) @binding(1) var photo: texture_2d<f32>;
@group(0) @binding(2) var lutNow: texture_2d<f32>;
@group(0) @binding(3) var lutRef: texture_2d<f32>;
@group(0) @binding(4) var smp: sampler;
@group(0) @binding(5) var msT: texture_2d<f32>;
const PI = 3.14159265; const RG = 6360.; const RT = 6460.; const MG = .62;
// The air is worked out at eight wavelengths, 410 to 690 nm, and only then turned into red, green and blue. With three it cannot get twilight right: ozone soaks up the orange light that grazes the Earth,
// which is what turns the sky deep blue after sunset, and three colours make that purple. Rayleigh scattering goes as 1 / wavelength^4; ozone follows its measured Chappuis absorption band; haze scatters a little more in the blue.
// The numbers at 440, 550 and 680 nm are those of Hillaire (2020) and Bruneton and Neyret (2008). almanac.ts holds the same tables.
// Haze is fitted to the sky photograph itself: thirteen times the textbook's spotless air (an optical depth of .07, an ordinary clear summer day), scattering a little less sharply forwards, and more in the blue than the red as real haze does. With it the model agrees with the photograph to about a tenth all over the sky.
const MSA = vec4f(.0761064, .0674317, .060365, .0545107); const MSB = vec4f(.049591, .0454058, .0418074, .0386845); const MEA = vec4f(.0838009, .0742491, .066468, .0600218); const MEB = vec4f(.0546047, .0499964, .0460342, .0425955);
const BRA = vec4f(.0439047, .0302549, .021521, .0157233); const BRB = vec4f(.011753, .00896039, .00695013, .00547331); const BOA = vec4f(2.76618e-05, .000116179, .000533872, .0013001); const BOB = vec4f(.00248956, .00260346, .00138309, .000650051);
/// Eight wavelengths to red, green and blue: the eye's colour matching functions (Wyman, Sloan and Shirley's 2013 fit) weighted by the sun's spectrum, set so that sunlight above the air is white.
fn rgbOf(a: vec4f, b: vec4f) -> vec3f { return max(vec3f(dot(a, vec4f(.0212093, .0416973, -.170156, -.240323)) + dot(b, vec4f(.348642, .73134, .251181, .0164098)), dot(a, vec4f(-.0212399, -.0672222, .175756, .538163)) + dot(b, vec4f(.384842, .0145549, -.0248949, .0000408533)), dot(a, vec4f(.151857, .736358, .222619, -.0365832)) + dot(b, vec4f(-.0532855, -.018014, -.00258128, -.000369958))), vec3f(0.)); }
fn ext(h: f32, k: i32) -> vec4f { return select(BRA, BRB, k == 1) * exp(-h / 8.) + select(MEA, MEB, k == 1) * exp(-h / 1.2) + select(BOA, BOB, k == 1) * max(0., 1. - abs(h - 25.) / 15.); }
fn sca(h: f32, k: i32) -> vec4f { return select(BRA, BRB, k == 1) * exp(-h / 8.) + select(MSA, MSB, k == 1) * exp(-h / 1.2); }
fn hit(p: vec3f, d: vec3f, R: f32) -> vec2f { let b = dot(p, d); let q = b * b - (dot(p, p) - R * R); if (q < 0.) { return vec2f(-1.); } let s = sqrt(q); return vec2f(-b - s, -b + s); }
/// How much sunlight reaches a point in the air: none in the Earth's shadow.
fn toSun(p: vec3f, s: vec3f, k: i32) -> vec4f { if (hit(p, s, RG).x > 0.) { return vec4f(0.); } let t = hit(p, s, RT).y; var od = vec4f(0.); for (var i = 0; i < 12; i++) { od += ext(length(p + s * t * (f32(i) + .5) / 12.) - RG, k) * t / 12.; } return exp(-od); }
fn msAt(h: f32, mus: f32, k: i32) -> vec4f { return textureSampleLevel(msT, smp, vec2f((clamp(mus * .5 + .5, .02, .98) + f32(k)) * .5, clamp(h / 100., .02, .98)), 0.); }
/// Brightness of clear air looking one way with the sun another, for four of the eight wavelengths: sunlight scattered once on its way down, plus the light that has bounced around the air more than once (the table made by ms below).
fn air(view: vec3f, sun: vec3f, k: i32) -> vec4f {
  let o = vec3f(0., RG + .25, 0.); let g = hit(o, view, RG); var t1 = hit(o, view, RT).y; if (g.x > 0.) { t1 = g.x; }
  let mu = dot(view, sun); let pr = 3. / (16. * PI) * (1. + mu * mu); let pm = 3. / (8. * PI) * (1. - MG * MG) * (1. + mu * mu) / ((2. + MG * MG) * pow(1. + MG * MG - 2. * MG * mu, 1.5)); var L = vec4f(0.); var T = vec4f(1.); let br = select(BRA, BRB, k == 1);
  for (var i = 0; i < 24; i++) {
    let a = f32(i) / 24.; let b = f32(i + 1) / 24.; let t = t1 * (a * a + b * b) * .5; let ds = t1 * (b * b - a * a); let p = o + view * t; let R = length(p); let h = R - RG; let e = ext(h, k);
    let S = (br * exp(-h / 8.) * pr + select(MSA, MSB, k == 1) * exp(-h / 1.2) * pm) * toSun(p, sun, k) + sca(h, k) * msAt(h, dot(sun, p) / R, k); let tr = exp(-e * ds); L += T * S * (1. - tr) / max(e, vec4f(1e-9)); T *= tr;
  }
  return L;
}
// The clear-air table: all the way round, with most of its rows spent near the horizon, where the sky changes fastest.
fn lutDir(uv: vec2f) -> vec3f { let az = uv.x * 2. * PI; let c = 1. - 2. * uv.y; let el = sign(c) * c * c * PI / 2.; return vec3f(cos(el) * cos(az), sin(el), cos(el) * sin(az)); }
fn lutUv(d: vec3f) -> vec2f { let el = asin(clamp(d.y, -1., 1.)); let c = sign(el) * sqrt(abs(el) / (PI / 2.)); return vec2f(fract(atan2(d.z, d.x) / (2. * PI) + 1.), clamp((1. - c) * .5, .004, .996)); }
fn envUv(d: vec3f) -> vec2f { return vec2f(fract(atan2(d.z, d.x) / (2. * PI) + 1.), acos(clamp(d.y, -1., 1.)) / PI); }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }
fn h21(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
fn vn(p: vec2f) -> f32 { let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2f(1., 0.)), u.x), mix(h21(i + vec2f(0., 1.)), h21(i + vec2f(1., 1.)), u.x), u.y); }
fn fbm2(p: vec2f) -> f32 { return vn(p) * .5 + vn(p * 2.03 + 11.) * .25 + vn(p * 4.1 + 5.) * .15 + vn(p * 8.3 + 2.) * .1; }
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
/// Light scattered twice and more, after Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique" (2020), section 5.5: for every height and sun angle,
/// how bright the air is when lit from all sides by once-scattered light (and by the sunlit ground), and how much of any even glow it passes on; the endless bounces after that sum to 1 / (1 - passed on).
/// The left half of the table holds the four shorter wavelengths, the right half the four longer.
@fragment fn ms(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let k = i32(at.x >= 32.); let uv = vec2f(fract(at.x / 32.), at.y / 32.); let mus = uv.x * 2. - 1.; let o = vec3f(0., RG + max(uv.y * 100., .01), 0.); let sun = vec3f(sqrt(max(1. - mus * mus, 0.)), mus, 0.); var L2 = vec4f(0.); var fm = vec4f(0.);
  for (var i = 0; i < 64; i++) {
    let ct = 1. - 2. * (f32(i % 8) + .5) / 8.; let st = sqrt(1. - ct * ct); let ph = 2. * PI * (f32(i / 8) + .5) / 8.; let d = vec3f(st * cos(ph), ct, st * sin(ph)); let g = hit(o, d, RG); var t1 = hit(o, d, RT).y; if (g.x > 0.) { t1 = g.x; } var T = vec4f(1.); var L = vec4f(0.); var Lf = vec4f(0.);
    for (var j = 0; j < 20; j++) { let p = o + d * t1 * (f32(j) + .5) / 20.; let h = length(p) - RG; let e = ext(h, k); let tr = exp(-e * t1 / 20.); let w = T * sca(h, k) * (1. - tr) / max(e, vec4f(1e-9)); L += w * toSun(p, sun, k) / (4. * PI); Lf += w; T *= tr; }
    if (g.x > 0.) { let p = o + d * t1; let n = normalize(p); L += T * toSun(p + n * .01, sun, k) * max(dot(n, sun), 0.) * .3 / PI; }
    L2 += L / 64.; fm += Lf / 64.;
  }
  return L2 / (vec4f(1.) - fm);
}
@fragment fn lut(@builtin(position) p: vec4f) -> @location(0) vec4f { let d = lutDir(p.xy / vec2f(256., 128.)); var c = rgbOf(air(d, U.sun.xyz, 0), air(d, U.sun.xyz, 1)) * U.sunI.rgb; if (U.moonI.r + U.moonI.b > 0.) { c += rgbOf(air(d, U.moon.xyz, 0), air(d, U.moon.xyz, 1)) * U.moonI.rgb; } return vec4f(c, 1.); }
fn relit(at: vec4f) -> vec4f {
  let uv = at.xy * U.misc.zw; let t = uv.y * PI; let f = uv.x * 2. * PI; let d = vec3f(sin(t) * cos(f), cos(t), sin(t) * sin(f)); let P = textureSampleLevel(photo, smp, uv, 0.).rgb; 
  let el = asin(clamp(d.y, -1., 1.)); let Ln = textureSampleLevel(lutNow, smp, lutUv(d), 0.).rgb; let Lr = max(textureSampleLevel(lutRef, smp, lutUv(d), 0.).rgb, vec3f(1e-5));
  var c = Ln; // the air itself is the model's alone; of the photograph only the land remains, and the clouds are laid over it afterwards (clouds.wgsl)
  { let low = smoothstep(.22, .02, U.sun.y) * smoothstep(-.28, -.06, U.sun.y); c = max(mix(vec3f(lum(c)), c, 1. + .24 * low), vec3f(0.)) * mix(vec3f(1.), vec3f(1.05, .94, .82), low * smoothstep(.1, 1., dot(d, U.sun.xyz))); } /* film loves a low sun */
  // the far hills and woods are told from sky by their colour and darkness, and get the light that falls on ground instead
  var eN = vec3f(0.); var eR = vec3f(0.); for (var k = 0; k < 7; k++) { var q = vec3f(0., 1., 0.); if (k > 0) { let a = f32(k) * PI / 3.; q = vec3f(.819 * cos(a), .574, .819 * sin(a)); } eN += textureSampleLevel(lutNow, smp, lutUv(q), 0.).rgb * q.y; eR += textureSampleLevel(lutRef, smp, lutUv(q), 0.).rgb * q.y; } let ground = (U.land.rgb + eN * (PI / 4.44) * (1. - U.land.w * .72) + vec3f(.0010, .0014, .0021)) / (U.refE.rgb + eR * (PI / 4.44));
  var land = 0.; if (el < .36) { land = max(smoothstep(.74, .52, P.b / max(P.g, 1e-4)), smoothstep(.4, .18, lum(P) / max(lum(Lr), 1e-4))) * smoothstep(.36, .31, el) * (1. - smoothstep(.12, .17, el) * smoothstep(.75, 1.05, lum(P) / max(lum(Lr), 1e-4))) /* that high up only the photograph's own sun and clouds are so bright */; } if (el < -.012) { land = 1.; } if (U.refE.w > .5) { /* by the sea there are no far hills: only air, down to the line where the water begins */ land = smoothstep(-.0045, -.0085, el); /* from a cliff the horizon lies a little below eye level */ c = mix(c, textureSampleLevel(lutNow, smp, lutUv(normalize(vec3f(d.x, max(-d.y, .01), d.z))), 0.).rgb * mix(.42, .10, smoothstep(0., -.5, el)) + (U.land.rgb + eN * .7) * vec3f(.007, .013, .013), land); } else { c = mix(c, P * ground, land); }
  let open = 1. - land; let bare = 1. - U.land.w; /* clouds and the closed sky are laid over this afterwards (clouds.wgsl) */
  if (U.land.w > 0.) { let q = d.xz / max(d.y + .1, .04); let n = fbm2(q * .9 + vec2f(U.misc.x * .004, 0.)); let low = fbm2(q * 3.1 - vec2f(U.misc.x * .009, 3.)); c = mix(c, U.deck.rgb * (.62 + .55 * n + .22 * low) * mix(1.22, .9, smoothstep(0., .7, d.y)), U.land.w * (1. - land)); }
  if (U.misc.y < .5) {
    if (U.deck.w > .002 && d.y > 0.) { let band = exp(-pow(dot(d, normalize(vec3f(.42, .35, .84))), 2.) * 14.); c += vec3f(.55, .62, .8) * .0028 * band * (.4 + fbm2(d.xz / (d.y + .3) * 5.)) * U.deck.w * open * bare * smoothstep(.015, .22, d.y); }
    c += U.disc.rgb * smoothstep(.999983, .999991, dot(d, U.sun.xyz)) * open;
    /* the moon itself is drawn with the stars (moonAt in light.wgsl): this picture is far too coarse for it */
  }
  return vec4f(c, open); // the fourth number says how much open sky this is, so stars know where they may show
}
@fragment fn relight(@builtin(position) at: vec4f) -> @location(0) vec4f { return relit(at); }
// The same, a strip at a time: when the clock moves the sun a hair's breadth, the sky is relit over many frames instead of holding one up.
@group(0) @binding(8) var made: texture_storage_2d<rgba16float, write>;
@group(0) @binding(9) var<uniform> row: vec4u;
@compute @workgroup_size(8, 8) fn strip(@builtin(global_invocation_id) g: vec3u) { let q = g.xy + vec2u(0u, row.x); textureStore(made, q, relit(vec4f(vec2f(q) + .5, 0., 1.))); }
@group(0) @binding(6) var cloudMap: texture_2d_array<f32>;
@group(0) @binding(7) var<uniform> pick: vec4f; // which of the three pictures of the clouds, size of this one, looks per point along each side
/// Air, hills and clouds put together: what windows mirror, what rough surfaces are lit by, and what the light is measured from.
@fragment fn gather(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let c = textureSampleLevel(photo, smp, at.xy / pick.yz, 0.); var k = vec4f(0.); let n = i32(pick.w); for (var i = 0; i < n * n; i++) { let uv = (at.xy - .5 + (vec2f(f32(i % n), f32(i / n)) + .5) / f32(n)) / pick.yz; let el = PI / 2. - uv.y * PI; if (el < .004) { k += vec4f(0., 0., 0., 1.); } else { k += textureSampleLevel(cloudMap, smp, vec2f(uv.x, clamp(pow(el / (PI / 2.), .625), .0015, .9985)), i32(pick.x), 0.); } } k /= f32(n * n);
  return vec4f(mix(c.rgb, c.rgb * k.a + k.rgb, c.a), c.a * k.a);
}