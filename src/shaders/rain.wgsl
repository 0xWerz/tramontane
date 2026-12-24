// Rain in the air and the reach of the headlamps: shared by the lighting, which needs the lamps, and the final pass, which lays the rain over the picture.
/// How much headlamp light reaches a point (in the car's own space), whichever way a surface there may face. Brightest just under the cut-off, where the road is furthest: that is how a dipped beam lights the road evenly instead of only the first few metres.
const LAMP = vec3f(.62, .61, 1.96); /* the left headlamp, from the road up and from the middle of the wheelbase; the renderer writes the present car's in here */
/// The upper edge of the beam. A sealed beam has no shade inside to cut it off, only the ribs of its glass: half a degree up there is still a tenth of the light, at one degree a twentieth, so that a tree or a face fades into the dark instead of ending at a line.
fn cutoff(p: f32) -> f32 { return 1. / (1. + pow(max(p + .014, 0.) / .009, 2.2)); }
fn lampAt(q: vec3f, i: i32) -> f32 { let v = q - LAMP * vec3f(select(-1., 1., i == 1), 1., 1.); let d2 = dot(v, v); let pitch = asin(clamp(v.y / sqrt(d2), -1., 1.)); let yaw = atan2(v.x, v.z); return 4300. * exp(-yaw * yaw / .24) * max(.010 + .99 * cutoff(pitch), .30 * cutoff(pitch - min(max(-yaw, 0.) * .268, .085)) * smoothstep(.0, .06, -yaw)) * min(1., pow(.03 / max(-pitch, .001), 2.)) / (d2 + 70.) * 1.15 /* a little gentler close by than the plain square of the distance: the eye does the same, and a wall next to the car would burn out white */ * (1. - F.sunAt.w) /* kept down while the sky is bright */ * smoothstep(.02, .42, v.z / sqrt(d2)); }
/// Rain, as it falls through the air between the eye and whatever is behind it. A raindrop falls at about 8 m/s and is caught by the eye over about an eightieth of a second (nothing else in this game is blurred by its motion, so the rain is blurred as little as still reads as rain), so what is seen is a streak:
/// short and steep when standing still, long and nearly level from a fast car, leaning with the wind. Each drop is a lens that gathers light from all round, so it shows about as bright as the sky,
/// and far brighter where headlamps catch it (Garg and Nayar, "Photorealistic Rendering of Rain Streaks", 2006; Tatarchuk, "Artist-Directable Real-Time Rain Rendering in City Environments", 2006).
/// Seen from a moving car all the rain seems to come from one point ahead, as shooting stars do from their radiant. So the drops are placed on four tubes round the line through the eye along which the rain
/// is moving past it, 1, 2, 4 and 8 metres out: standing still those are upright tubes of falling streaks, at speed a tunnel of streaks rushing by. A tube further off than the thing looked at is not drawn there,
/// so rain passes behind the car and in front of the hills; and none nearer than `near`, which keeps it out of the cabin. It is laid over the finished picture rather than drawn into the scene, because the smoothing between frames that steadies everything else would wipe out anything this thin and this fast.
fn rainIn(d: vec3f, dist: f32, near: f32) -> vec3f {
  let rel = F.fall.xyz; /* how the drops move past the eye, whether it rides along or stands by the road (renderer.ts) */ let sp = length(rel); let A = rel / sp;
  let e1 = normalize(cross(A, select(vec3f(1., 0., 0.), vec3f(0., 0., 1.), abs(A.x) > .8))); let e2 = cross(A, e1); let da = dot(d, A); let dp = d - A * da; let sn = length(dp); if (sn <= .10) { return vec3f(0.); } /* fades to nothing there anyway */ let phi = atan2(dot(dp, e2), dot(dp, e1)) / (2. * PI) + .5;
  let ang = 2. / (F.proj.y * F.size.y); let len = max(sp * .0125, select(.12, .26, F.film.x > 0.)); let sky = irr(vec3f(0., 1., 0.)) * .95 + F.sunColor.rgb * (.06 + .5 * pow(max(dot(d, F.sun.xyz), 0.), 6.)); var c = vec3f(0.); var r = 1.;
  for (var k = 0; k < 4; k++) {
    let t = r / sn; if (t >= dist || t >= 20.) { break; } if (t > near) { let fk = f32(k); let q = F.cam.xyz + d * t; var wide = max(.0012, .8 * ang * t); if (F.film.x > 0.) { let b = F.film.y * abs(1. / F.film.x - 1. / t) * t / F.proj.y * .7; wide = min(sqrt(wide * wide + b * b), .0062 * r); } /* out of focus a streak is wide and faint */ let xi = phi * 230.; let col = floor(xi); let h2 = hash3(vec3f(col, fk, 9.)); let fx = (fract(xi) - (.2 + .6 * h2)) * r * (2. * PI / 230.); if (fx * fx > 5.5 * wide * wide) { r *= 2.; continue; } /* nothing of this column's streaks reaches this pixel */ let h1 = hash3(vec3f(col, fk, 3.));
      let si = t * da / (len * 5.) - F.fall.w + h1 * 31.; let h3 = hash3(vec3f(col, floor(si), fk + 20.));
      if (h3 < .6 * F.shock.z) { let fs = fract(si) * 5.; let along = smoothstep(0., .3, fs) * smoothstep(1., .3, fs) * (.85 + .15 * sin(fs * 17. + h1 * 40.)); /* a falling drop wobbles, which gives a streak its faint beading */
        var lit = sky; if (F.more.x > .01) { let qc = (F.carInv * vec4f(q, 1.)).xyz; lit += HOT * min((lampAt(qc, 0) * F.carInv[0].w + lampAt(qc, 1) * F.carInv[1].w) * .05, .45) * F.more.x; }
        c += lit * exp(-fx * fx / (wide * wide)) * along * min(1., .0022 / wide) * (.35 + h3) * smoothstep(20., 6., t) * smoothstep(.10, .42, sn); } /* only the drops within a few car lengths can be told apart. Without this, at speed, every far drop crowds towards the point the rain seems to come from and makes a burst of sparks in the sky */ } /* a drop is a millimetre or two across: once that is less than a pixel it is drawn a pixel wide and that much fainter, so the far ones melt into a veil instead of a snowstorm of dots */
    r *= 2.;
  }
  return c * .42;
}
/// The same for the modes below Maximum: a pixel hardly ever holds two drops, so the light on them is worked out once, where the brightest is, and not for each of the four tubes.
fn rainFew(d: vec3f, dist: f32, near: f32) -> vec3f {
  let rel = F.fall.xyz; let sp = length(rel); let A = rel / sp; let e1 = normalize(cross(A, select(vec3f(1., 0., 0.), vec3f(0., 0., 1.), abs(A.x) > .8))); let e2 = cross(A, e1); let da = dot(d, A); let dp = d - A * da; let sn = length(dp); if (sn <= .10) { return vec3f(0.); } let phi = atan2(dot(dp, e2), dot(dp, e1)) / (2. * PI) + .5;
  let ang = 2. / (F.proj.y * F.size.y); let len = max(sp * .0125, select(.12, .26, F.film.x > 0.)); var much = 0.; var most = 0.; var at = 0.; var r = 1.;
  for (var k = 0; k < 4; k++) {
    let t = r / sn; if (t >= dist || t >= 20.) { break; } if (t > near) { let fk = f32(k); var wide = max(.0012, .8 * ang * t); if (F.film.x > 0.) { let b = F.film.y * abs(1. / F.film.x - 1. / t) * t / F.proj.y * .7; wide = min(sqrt(wide * wide + b * b), .0062 * r); } let xi = phi * 230.; let col = floor(xi); let h2 = hash3(vec3f(col, fk, 9.)); let fx = (fract(xi) - (.2 + .6 * h2)) * r * (2. * PI / 230.);
      if (fx * fx <= 5.5 * wide * wide) { let h1 = hash3(vec3f(col, fk, 3.)); let si = t * da / (len * 5.) - F.fall.w + h1 * 31.; let h3 = hash3(vec3f(col, floor(si), fk + 20.));
      if (h3 < .6 * F.shock.z) { let fs = fract(si) * 5.; let along = smoothstep(0., .3, fs) * smoothstep(1., .3, fs) * (.85 + .15 * sin(fs * 17. + h1 * 40.));
        let a = exp(-fx * fx / (wide * wide)) * along * min(1., .0022 / wide) * (.35 + h3) * smoothstep(20., 6., t) * smoothstep(.10, .42, sn); much += a; if (a > most) { most = a; at = t; } } } }
    r *= 2.;
  }
  if (much <= 0.) { return vec3f(0.); } var lit = irr(vec3f(0., 1., 0.)) * .95 + F.sunColor.rgb * (.06 + .5 * pow(max(dot(d, F.sun.xyz), 0.), 6.)); if (F.more.x > .01) { let q = (F.carInv * vec4f(F.cam.xyz + d * at, 1.)).xyz; lit += HOT * min((lampAt(q, 0) * F.carInv[0].w + lampAt(q, 1) * F.carInv[1].w) * .05, .45) * F.more.x; } return lit * much * .42;
}
/// How strongly a falling drop sends light on, by the angle it is turned through (1 would be the same in every direction): nearly all of it goes on ahead, bent a little, very little goes sideways, and some comes back, most of it at the angle of the rainbow (geometrical optics of a water sphere; van de Hulst, "Light Scattering by Small Particles", 1957).
fn dropPhase(c: f32) -> f32 { let a = acos(clamp(c, -1., 1.)); let bow = (a - 2.41) / .09; return .09 + 2.6 * exp(-a / .34) + .34 * exp(-bow * bow) + .22 * smoothstep(2.4, 3.1, a); }
/// The rain in the beams of the headlamps, near or far: that is where rain shows at night. Drops a millimetre or so in radius, lit by the lamps they fall past, on shells round the line of their fall that stand closer together nearby. Their brightness is what a drop that size, spread along its streak and over the width of a pixel, really has.
fn rainLit(d: vec3f, dist: f32, near: f32) -> vec3f {
  let on = vec2f(F.carInv[0].w, F.carInv[1].w) * F.more.x; if (on.x + on.y < .01) { return vec3f(0.); }
  let o = (F.carInv * vec4f(F.cam.xyz, 1.)).xyz; let u = (F.carInv * vec4f(d, 0.)).xyz; let v = select(u, vec3f(1e-5), abs(u) < vec3f(1e-5)); let ta = (vec3f(-9., -.3, LAMP.z) - o) / v; let tb = (vec3f(9., 1.9, LAMP.z + 13.) - o) / v; let n3 = min(ta, tb); let f3 = max(ta, tb); let t0 = max(max(n3.x, n3.y), max(n3.z, near)); let t1 = min(min(f3.x, f3.y), min(f3.z, dist)); if (t1 <= t0) { return vec3f(0.); }
  let rel = F.fall.xyz; let sp = length(rel); let A = rel / sp; let e1 = normalize(cross(A, select(vec3f(1., 0., 0.), vec3f(0., 0., 1.), abs(A.x) > .8))); let e2 = cross(A, e1); let da = dot(d, A); let dp = d - A * da; let sn = length(dp); if (sn < .03) { return vec3f(0.); }
  let phi = atan2(dot(dp, e2), dot(dp, e1)) / (2. * PI) + .5; let ang = 2. / (F.proj.y * F.size.y); let run = max(sp * .0125, select(.12, .30, F.film.x > 0.)); /* a film camera's shutter stays open longer than a glance */ let first = ceil(log(max(t0 * sn, .25)) / .158); let per = 1. / sn; var c = 0.;
  for (var i = 0; i < 13; i++) {
    let k = first + f32(i); let r = exp(k * .158); let t = r * per; if (t > t1) { break; } let n = floor(r * 128.) + 1.; let xi = phi * n; let col = floor(xi); let h2 = hash3(vec3f(col, k, 59.));
    var wide = max(.0014, .8 * ang * t); if (F.film.x > 0.) { let b = F.film.y * abs(1. / F.film.x - 1. / t) * t / F.proj.y * .7; wide = min(sqrt(wide * wide + b * b), .03); }
    let fx = (fract(xi) - (.25 + .5 * h2)) * r * 2. * PI / n; let off = fx * fx / (wide * wide); if (off > 5.5) { continue; }
    let h1 = hash3(vec3f(col, k, 43.)); let si = t * da / (run * 5.) - F.fall.w + h1 * 31.; let fs = fract(si) * 5.; if (fs > 1.) { continue; } let h3 = hash3(vec3f(col, floor(si), k + 70.)); if (h3 > .72 * F.shock.z) { continue; }
    let shape = exp(-off) * smoothstep(0., .3, fs) * smoothstep(1., .3, fs);
    let q = o + u * t; let big = 2.2e-6 * (.5 + 5. * h1 * h1 * h1); var e = 0.; for (var j = 0; j < 2; j++) { if (on[j] > 0.) { let l = q - LAMP * vec3f(select(-1., 1., j == 1), 1., 1.); let d2 = dot(l, l); let ahead = l.z / sqrt(d2); e += on[j] * (lampAt(q, j) + 90. * smoothstep(0., .5, ahead) / d2) * dropPhase(-dot(l, u) / sqrt(d2)); } }
    c += shape * min(e, 9000.) * big * .25 / (1.77 * wide * run) * smoothstep(.5, 3., t); /* a drop right in front of the lens passes too fast to be seen */
  }
  return c / (1. + c * 1.6) * HOT;
}
