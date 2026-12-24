struct Frame {
  viewProj: mat4x4f, viewProjNJ: mat4x4f, prevViewProj: mat4x4f, invViewProj: mat4x4f, view: mat4x4f, cascade: array<mat4x4f, 3>,
  cam: vec4f, sun: vec4f, sunColor: vec4f, size: vec4f, jitter: vec4f, proj: vec4f, fx: vec4f, splits: vec4f, sh: array<vec4f, 9>, shock: vec4f, fx2: vec4f, car: vec4f, carInv: mat4x4f, probe: vec4f, paint: vec4f, wear: vec4f, dents: array<vec4f, 8>, dyn: mat4x4f, dyn2: mat4x4f, rivalInv: mat4x4f, rival: vec4f, q: vec4f, q2: vec4f, more: vec4f, look: vec4f, cl0: vec4f, cl1: vec4f, cl2: vec4f, cl3: vec4f, warm: vec4f, storm: vec4f, bolt: vec4f, lamps: array<vec4f, 16>, film: vec4f, tail: vec4f, panel: vec4f, panelC: vec4f, fall: vec4f, box: vec4f, box2: vec4f, beam: vec4f, beam2: vec4f, moon: vec4f, sunAt: vec4f, up: vec4f, up2: vec4f,
};
// sunAt: where the sun stands, and how far the headlamps' beams are kept down against a bright sky (0 to 1)
// panel: the middle of the instruments in the car's own space, and half their width; panelC: the light they send out, straight at the driver (brightness times lit area, m2)
// tail: how strongly the right and the left tail lamp shine over the road (set against the headlamps by eye, not in candela; the brakes make them eight times as strong), and those of the other car, both alike; all 0 by day
// film: only while a film shot is on: how far away it is sharp (m, 0 for a lens that is sharp everywhere), how strong the lens blurs the rest | zw, always: how far the wipers are through their stroke (0 to 1), how many seconds one takes there and back (0 when they are parked)
// lamps: the eight fixed lamps nearest to the camera, two numbers each: place and reach, then colour times strength (candela)
// storm: where its front and its back edge stand, metres along the wind from the middle of the valley, how much of it there is, how much light a stroke of lightning throws over the land | bolt: which way the stroke is, how bright, how high it starts (as a slope), its shape // cl0: how far the clouds have moved since each of the two pictures of them was drawn, seen from the camera; cl1: over the ground; cl2: how far the newer has taken over, their height, which two pictures; cl3: width of the shadow picture in km, 1 when there are any
// look: gear (0 when going backwards), what turns metres a second into the speed shown, the white balance for red and for blue | cam.w time | sun.w unused | sunColor.w fog density | jitter.z frame, .w near | fx: wetness, flash, hurt, exposure | splits: cascade radii
// wear: mud, dust, which shadow maps are showing | dyn: the car's own shadow map, dyn2 and rivalInv: the same for the other car in a race, rival.w: 1 if there is one | dents: where on the car (its own space), how deep
// q: grass thickness, where grass ends, shadow samples, fog steps | q2: ambient shading directions, mirror reflections, 1 when the sky has been relit, where grass starts to thin
// more: headlamps on (0 to 1), lamps lit in windows, how far the leaves have turned (below zero: how fresh the spring green is), how bare the trees are
// box, box2: the only part of each car's own shadow map that can have anything in it, as seen from a point that may look as far as the sun's soft edge reaches: left, top, right, bottom
// beam: the lens of the lighthouse, and how brightly it burns; beam2: which way it looks (x, z). It sends one beam forwards and one back
// moon: where it stands and how bright its disc is, sunAt: where the sun really is, also at night
// up: when the picture is drawn small and rebuilt: size of a finished pixel in drawn ones (1 if not), how much sharper to read textures, size of the finished picture | up2: how much the finished picture is sharpened, .w the least width of a power line in drawn pixels, .yz where in its pixels the last frame was sampled (uv)
// shock: revs, how wet the ground is, how hard it rains, how bright the stars are | fx2: brake lights, dt, wind, speed | car: position, how far night has fallen
@group(0) @binding(0) var<uniform> F: Frame;
const PI = 3.14159265;
const HOT = vec3f(1., .76, .46); // the light of a tungsten headlamp, against the white of the day
const HW = 1024.; // half the width of the world, in metres; the renderer puts the real figure here
const BORE = vec4f(0., 0., 1., 0.); // the tunnel: where it starts (x, z) and which way it runs; the renderer puts the real figures here and in the next line
const TAIL = vec3f(.53, .66, -2.05); // the left tail lamp, as LAMP in rain.wgsl; the renderer writes the present car's in here
/// One tail lamp as a place in the car's own space sees it: which way it is, and how much of its light arrives there.
fn tailAt(q: vec3f, side: f32) -> vec4f { let v = TAIL * vec3f(side, 1., 1.) - q; let d2 = dot(v, v) + .02; let L = v / sqrt(d2); return vec4f(L, pow(max(L.z, 0.), 6.) /* it is made to be seen from behind, and lets little fall straight down */ * smoothstep(0., 2.2, v.z) /* the bumper keeps it off the road close behind */ / d2); }
// the car's mirrors: inside, right, left. Where each glass is in the car's own space and how much it bulges (1 / metres), which way it faces, and how far to the sides and up the picture of the road behind reaches (tangents). The renderer puts the present car's in here
const GLASS = array<vec4f, 3>(vec4f(0., 9., 0., 0.), vec4f(0., 9., 0., 0.), vec4f(0., 9., 0., 0.));
const GLASS_N = array<vec3f, 3>(vec3f(0., 0., -1.), vec3f(0., 0., -1.), vec3f(0., 0., -1.));
const REACH = vec2f(.26, .114);
const BORE2 = vec3f(1., 0., 0.); // how long it is, and how high its road stands at each end
/// Where a point is in the tunnel: metres in from its start, to the side, above its road.
fn bore(p: vec3f) -> vec3f { let d = p.xz - BORE.xy; let s = dot(d, BORE.zw); return vec3f(s, d.y * BORE.z - d.x * BORE.w, p.y - mix(BORE2.y, BORE2.z, s / BORE2.x)); }
/// How high the roof stands above the road this far to the side; below zero outside it. As in tunnel.ts.
fn roofAt(l: f32) -> f32 { let k = l / 7.9; if (abs(k) >= 1.) { return -1.; } return 3.0 + 4.5 * sqrt(1. - k * k); }
/// How much of the sky's light still finds its way to a point: all of it, except in the tunnel, where it dies away a few metres in.
fn daylit(p: vec3f) -> f32 { if (HW < 1500.) { return 1.; } let q = bore(p); if (q.x < -2.2 || q.x > BORE2.x + 2.2 || abs(q.y) > 8.4 || q.z > 7.9 || q.z < -2.) { return 1.; } let a = min(q.x, BORE2.x - q.x) + 2.2; return .90 * exp(-a / 6.) + .10 * exp(-a / 26.); }
const HALF = 9.; // half the width of the road, as in track.ts; the renderer puts the real figures here and in the next two lines
const LANE = 4.5; // the width of a lane: two each way on the racing roads, one each way on the coast
const EDGE = .48; // how far in from the edge of the tarmac the white line runs
fn hash3(p: vec3f) -> f32 { var q = fract(p * .1031); q += dot(q, q.zyx + 31.32); return fract((q.x + q.y) * q.z); }
fn noise3(p: vec3f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f);
  let a = mix(mix(hash3(i), hash3(i + vec3f(1, 0, 0)), u.x), mix(hash3(i + vec3f(0, 1, 0)), hash3(i + vec3f(1, 1, 0)), u.x), u.y);
  let b = mix(mix(hash3(i + vec3f(0, 0, 1)), hash3(i + vec3f(1, 0, 1)), u.x), mix(hash3(i + vec3f(0, 1, 1)), hash3(i + vec3f(1, 1, 1)), u.x), u.y);
  return mix(a, b, u.z);
}
fn fbm(p: vec3f) -> f32 { return noise3(p) * .53 + noise3(p * 2.03 + 7.) * .27 + noise3(p * 4.1 + 3.) * .2; }
/// Interleaved gradient noise, shifted each frame so temporal AA averages it away.
fn ign(px: vec2f, k: f32) -> f32 {
  // drawn small, a finished pixel gets its samples only every second, sixth or twelfth frame, and that shift comes round to the same few values at those steps: a hatch would stay in the leaves. Steps of the golden ratio never do, and a grain without a pattern leaves none behind
  if (F.up.x < 1.) { return fract(hash3(vec3f(floor(px), k)) + .6180340 * (F.jitter.z % 1024.)); }
  let q = px + 5.588238 * ((F.jitter.z + k * 17.) % 64.); return fract(52.9829189 * fract(dot(q, vec2f(.06711056, .00583715)))); }
fn octEnc(n: vec3f) -> vec2f { let p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z)); let s = select(vec2f(-1.), vec2f(1.), p >= vec2f(0.)); return select((1. - abs(p.yx)) * s, p, n.z >= 0.); }
fn octDec(e: vec2f) -> vec3f { var v = vec3f(e, 1. - abs(e.x) - abs(e.y)); let t = max(-v.z, 0.); v.x += select(t, -t, v.x >= 0.); v.y += select(t, -t, v.y >= 0.); return normalize(v); }
fn worldAt(uv: vec2f, d: f32) -> vec3f { let h = F.invViewProj * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., max(d, 1e-7), 1.); return h.xyz / h.w; }
fn viewAt(uv: vec2f, d: f32) -> vec3f { let z = F.jitter.w / max(d, 1e-7); let n = vec2f(uv.x * 2. - 1., 1. - uv.y * 2.) + F.proj.zw; return vec3f(n * z / F.proj.xy, -z); }
fn envUv(d: vec3f) -> vec2f { return vec2f(fract(atan2(d.z, d.x) / (2. * PI) + 1.), acos(clamp(d.y, -1., 1.)) / PI); }
fn irr(n: vec3f) -> vec3f { let s = F.sh; let c = max(s[0].rgb + s[1].rgb * n.y + s[2].rgb * n.z + s[3].rgb * n.x + s[4].rgb * n.x * n.y + s[5].rgb * n.y * n.z + s[6].rgb * (3. * n.z * n.z - 1.) + s[7].rgb * n.x * n.z + s[8].rgb * (n.x * n.x - n.y * n.y), vec3f(0.)); return mix(vec3f(dot(c, vec3f(.2126, .7152, .0722))), c, .80) * vec3f(1.03, 1., .97); }
/// Which of the four half-size points in each two by two is looked at in this frame, where only one is.
fn oneOf4() -> vec2i { let k = i32(F.jitter.z) & 3; return vec2i(k & 1, (k >> 1) ^ (k & 1)); }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }

/// The year turning, on the ground: grass goes on growing through a mild winter, only duller and mixed with straw; in spring it is fresh.
fn season(c: vec3f, p: vec2f) -> vec3f { let t = F.more.z; let b = F.more.w; if (abs(t) + b < .01) { return c; } let l = lum(c); let green = clamp((c.g - max(c.r * .92, c.b)) / max(c.g, .002) * 3.2, 0., 1.); if (t < 0.) { return mix(c, c * vec3f(.86, 1.08, .80), -t * green); }
  let n = noise3(vec3f(p * .013, 5.)) * .6 + noise3(vec3f(p * .21, 6.)) * .4; var o = mix(c, l * vec3f(1.55, 1.12, .42), t * green * .55 * n); return mix(o, l * vec3f(1.22, .98, .52), b * green * mix(.25, .95, n)); }
/// How many of a plant's leaves are down, 0 to 1. keep: what it holds on to through the winter, 1 for an evergreen.
fn bald(keep: f32) -> f32 { return (1. - keep) * clamp(smoothstep(.04, .55, F.more.w) + max(F.more.z, 0.) * .24, 0., 1.); }
/// A leaf at this time of year. Every tree turns in its own week and to its own colour, from the outside of the crown inwards; what still hangs on in winter is brown. An evergreen only looks a little darker.
fn turned(c: vec3f, seed: f32, keep: f32, spot: f32) -> vec3f { let t = F.more.z; let b = smoothstep(.04, .55, F.more.w); if (abs(t) + b < .01) { return c; } if (t < 0.) { return mix(c, c * vec3f(1.12, 1.22, .72), -t); } if (keep > .9) { return c * mix(vec3f(1.), vec3f(.72, .74, .80), max(t, b)); }
  let l = clamp(lum(c) / .040, .25, 2.2) * .75 + .25; let k = fract(seed * 23.7); let own = select(select(vec3f(.135, .052, .020), vec3f(.215, .092, .018), k < .72), vec3f(.245, .150, .022), k < .45); let when = smoothstep(.12, .55, t * 1.25 - fract(seed * 7.3) * .55 + (spot - .5) * .35);
  let o = mix(c, mix(own, vec3f(.10, .052, .024), step(.90, spot)) * l, when); return mix(o, vec3f(.088, .056, .033) * l, b); }
/// Wind as a travelling wave plus gusts; every plant and blade leans with the same field.
fn wind(p: vec3f) -> vec2f { return windAt(p, F.cam.w); }
fn windAt(p: vec3f, t: f32) -> vec2f { let g = noise3(vec3f(p.xz * .022 - vec2f(t * .55, t * .3), t * .05)); let r = noise3(vec3f(p.xz * .35 - vec2f(t * 2.1, t * 1.2), t * .4)) - .5; return vec2f(.86, .5) * (g * g * 1.5 + r * .55) * F.fx2.z; }
/// The air a moving car throws about: pushed out to both sides at its nose, dragged along behind it, and torn into eddies as the two meet. In the same units as `wind`. carInv[2].w: how sharply it is turning, one over the radius.
fn wake(p: vec3f) -> vec2f {
  let v = F.fx2.w; if (v < 4.) { return vec2f(0.); } let q = (F.carInv * vec4f(p, 1.)).xyz; if (abs(q.x) > 9. || q.z > 7. || q.z < -36.) { return vec2f(0.); }
  let back = max(-q.z - 1.6, 0.); let x = q.x - F.carInv[2].w * back * back * .5; let e = (q.z - 1.3) / 2.3; let push = sign(x) * exp(-max(abs(x) - .9, 0.) / 1.5) * exp(-e * e) * .34 * v; let wide = 1.25 + .17 * back;
  let pull = .46 * v * exp(-back / 11.) * exp(-x * x / (wide * wide)) * smoothstep(0., 2.2, back); let t = F.cam.w; let eddy = (sin(t * 17. + p.x * 2.3 + p.z * 1.7) + sin(t * 27. - p.x * 3.1 + p.z * 4.3) * .6) * pull * .45;
  return (vec2f(F.carInv[0].x, F.carInv[2].x) * (push + eddy) + vec2f(F.carInv[0].z, F.carInv[2].z) * pull) / 9.;
}
/// Fog lying in the low ground (almanac.ts says when): how thick it is at a spot, per metre. It has a top, like water in a bowl, but the top heaves slowly and tongues of it reach up the slopes. carInv[3].w: how thick; rivalInv[3].w: how high.
fn bankAt(p: vec3f) -> f32 { let b = F.carInv[3].w; let h = p.y - F.rivalInv[3].w; if (b <= 0. || h > 9.) { return 0.; } let t = F.cam.w; let lift = (noise3(vec3f(p.xz * .011 + vec2f(t * .012, t * .007), 3.)) - .5) * 9. + (noise3(vec3f(p.xz * .05 - vec2f(t * .03, 0.), p.y * .12 + t * .02)) - .5) * 4.; return b * smoothstep(2.2, -3.4, h - lift) * (.55 + .9 * noise3(vec3f(p.xz * .028 + vec2f(t * .05, t * .03), p.y * .09))); }
/// How much of it the light has come through to get there.
fn bankOver(p: vec3f) -> f32 { let b = F.carInv[3].w; if (b <= 0.) { return 0.; } return b * .9 * max(F.rivalInv[3].w - p.y, 0.) / max(F.sun.y, .10); }
