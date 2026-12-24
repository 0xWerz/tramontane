// What lies on the windscreen, drawn once when a car is made: the dust outside, which the wipers have cleaned in two arcs, with streaks in them and a ridge where the blades drop it; dried drops; and the thin greasy film inside, with the marks of the hand that last wiped it.
// Red: what is outside, in fifths. Green: the film inside. Blue: whether there is glass here at all.
@group(0) @binding(1) var dst: texture_storage_2d<rgba8unorm, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let g = unleaf((vec2f(id.xy) + .5) / vec2f(textureDimensions(dst)));
  let s = clamp((g.y - PANE_Y.x) / (PANE_Y.y - PANE_Y.x), 0., 1.) * 2.; let half = mix(mix(PANE_X.x, PANE_X.y, sqrt(min(s, 1.))), PANE_X.z, max(s - 1., 0.)); let on = smoothstep(half + .03, half, abs(g.x)) * smoothstep(PANE_Y.x - .02, PANE_Y.x + .02, g.y) * smoothstep(PANE_Y.y + .04, PANE_Y.y, g.y); 
  var arc = 0.; var line = 0.; var ridge = 0.;
  for (var k = 0; k < 2; k++) { let A = abs(select(WIPE0.w, WIPE1.w, k == 1)) * .5; let st = stroke(g, k); let r = st.x; let a = abs(st.y); let turn = smoothstep(A + .012, A - .012, a); let i = turn * smoothstep(WIPE_R.x - .004, WIPE_R.x + .005, r) * smoothstep(WIPE_R.y + .003, WIPE_R.y - .003, r);
    arc = max(arc, i); line = max(line, i * pow(noise3(vec3f(r * 310., a * 1.3, f32(k) * 9.)), 3.) * 2.2); ridge = max(ridge, max(turn * exp(-pow((r - WIPE_R.y) / .0055, 2.)), exp(-pow((a - A) * r / .005, 2.)) * smoothstep(WIPE_R.x, WIPE_R.x + .06, r) * smoothstep(WIPE_R.y, WIPE_R.y - .02, r)) * (.4 + noise3(vec3f(g * 40., 2.)))); }
  let cloud = noise3(vec3f(g * 6., 1.)) * .6 + noise3(vec3f(g * 23., 4.)) * .4; let ce = floor(g / .0085); let h = hash3(vec3f(ce, 21.)); let c0 = (ce + .3 + .4 * vec2f(h, hash3(vec3f(ce, 23.)))) * .0085; let rr = .0009 + .0019 * h * h; let q = length(g - c0) / rr; let spot = step(.62, hash3(vec3f(ce, 25.))) * smoothstep(1.25, .85, q) * mix(.45, 1., smoothstep(.45, .95, q)); /* a dried drop: a ring with little in the middle */
  let out = mix(.75 + 1.1 * cloud + 1.6 * spot, .16 + line * .40 + .30 * spot, arc) + ridge * 1.5 * (1. - .7 * arc);
  let sw = g + .05 * vec2f(noise3(vec3f(g * 4., 11.)), noise3(vec3f(g * 4., 17.))); let hand = noise3(vec3f((sw.x * .8 + sw.y * .6) * 9., (sw.y * .8 - sw.x * .6) * 90., 6.)); let film = .28 + .50 * hand * noise3(vec3f(g * 3., 8.));
  textureStore(dst, id.xy, vec4f(out / 5., film, on, 1.));
}
