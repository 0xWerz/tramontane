// Rain in the air and the reach of the headlamps: shared by the lighting, which needs the lamps, and the final pass, which lays the rain over the picture.
/// How much headlamp light reaches a point (in the car's own space), whichever way a surface there may face. Brightest just under the cut-off, where the road is furthest: that is how a dipped beam lights the road evenly instead of only the first few metres.
const LAMP = vec3f(.62, .16, 1.92); /* the left headlamp from the centre of mass; the renderer writes the present car's in here */
fn lampAt(q: vec3f, i: i32) -> f32 { let v = q - LAMP * vec3f(select(-1., 1., i == 1), 1., 1.); let d2 = dot(v, v); let pitch = asin(clamp(v.y / sqrt(d2), -1., 1.)); let yaw = atan2(v.x, v.z); return 4300. * exp(-yaw * yaw / .24) * max(mix(.022, 1., smoothstep(.002, -.016, pitch)), .30 * smoothstep(.004, -.014, pitch - min(max(-yaw, 0.) * .268, .085)) * smoothstep(.0, .06, -yaw)) * min(1., pow(.03 / max(-pitch, .001), 3.)) / d2 * step(0., v.z); }
/// Rain, as it falls through the air between the eye and whatever is behind it. A raindrop falls at about 8 m/s and is caught by the eye over about an eightieth of a second (nothing else in this game is blurred by its motion, so the rain is blurred as little as still reads as rain), so what is seen is a streak:
/// short and steep when standing still, long and nearly level from a fast car, leaning with the wind. Each drop is a lens that gathers light from all round, so it shows about as bright as the sky,
/// and far brighter where headlamps catch it (Garg and Nayar, "Photorealistic Rendering of Rain Streaks", 2006; Tatarchuk, "Artist-Directable Real-Time Rain Rendering in City Environments", 2006).
/// Seen from a moving car all the rain seems to come from one point ahead, as shooting stars do from their radiant. So the drops are placed on four tubes round the line through the eye along which the rain
/// is moving past it, 1, 2, 4 and 8 metres out: standing still those are upright tubes of falling streaks, at speed a tunnel of streaks rushing by. A tube further off than the thing looked at is not drawn there,
/// so rain passes behind the car and in front of the hills; and none nearer than `near`, which keeps it out of the cabin. It is laid over the finished picture rather than drawn into the scene, because the smoothing between frames that steadies everything else would wipe out anything this thin and this fast.
fn rainIn(d: vec3f, dist: f32, near: f32) -> vec3f {
  let fwd = normalize(vec3f(F.carInv[0].z, F.carInv[1].z, F.carInv[2].z)); let vr = vec3f(.86 * (F.fx2.z - 1.) * 4.5, -8.2, .5 * (F.fx2.z - 1.) * 4.5); let rel = vr - fwd * F.fx2.w; let sp = length(rel); let A = rel / sp;
  let e1 = normalize(cross(A, select(vec3f(1., 0., 0.), vec3f(0., 0., 1.), abs(A.x) > .8))); let e2 = cross(A, e1); let da = dot(d, A); let dp = d - A * da; let sn = length(dp); if (sn <= .10) { return vec3f(0.); } /* fades to nothing there anyway */ let phi = atan2(dot(dp, e2), dot(dp, e1)) / (2. * PI) + .5;
  let ang = 2. / (F.proj.y * F.size.y); let len = max(sp * .0125, .12); let sky = irr(vec3f(0., 1., 0.)) * .95 + F.sunColor.rgb * (.06 + .5 * pow(max(dot(d, F.sun.xyz), 0.), 6.)); var c = vec3f(0.); var r = 1.;
  for (var k = 0; k < 4; k++) {
    let t = r / sn; if (t >= dist || t >= 20.) { break; } if (t > near) { let fk = f32(k); let q = F.cam.xyz + d * t; let wide = max(.0012, .8 * ang * t); let xi = phi * 230.; let col = floor(xi); let h2 = hash3(vec3f(col, fk, 9.)); let fx = (fract(xi) - (.2 + .6 * h2)) * r * (2. * PI / 230.); /* most pixels have no drop near them, so that is asked first: four widths off, a ten-millionth of its light is left */
      if (abs(fx) < 4. * wide) { let h1 = hash3(vec3f(col, fk, 3.)); let si = dot(q - vr * F.cam.w, A) / (len * 5.) + h1 * 31.; let h3 = hash3(vec3f(col, floor(si), fk + 20.));
      if (h3 < .6 * F.shock.z) { let fs = fract(si) * 5.; let along = smoothstep(0., .3, fs) * smoothstep(1., .3, fs) * (.85 + .15 * sin(fs * 17. + h1 * 40.)); /* a falling drop wobbles, which gives a streak its faint beading */
        var lit = sky; if (F.more.x > .01) { let qc = (F.carInv * vec4f(q, 1.)).xyz; lit += vec3f(1., .80, .54) * min((lampAt(qc, 0) * F.carInv[0].w + lampAt(qc, 1) * F.carInv[1].w) * .05, .45) * F.more.x; }
        c += lit * exp(-fx * fx / (wide * wide)) * along * min(1., .0022 / wide) * (.35 + h3) * smoothstep(20., 6., t) * smoothstep(.10, .42, sn); } } /* only the drops within a few car lengths can be told apart. Without this, at speed, every far drop crowds towards the point the rain seems to come from and makes a burst of sparks in the sky */ } /* a drop is a millimetre or two across: once that is less than a pixel it is drawn a pixel wide and that much fainter, so the far ones melt into a veil instead of a snowstorm of dots */
    r *= 2.;
  }
  return c * .42;
}
/// The same for the modes below Maximum: a pixel hardly ever holds two drops, so the light on them is worked out once, where the brightest is, and not for each of the four tubes.
fn rainFew(d: vec3f, dist: f32, near: f32) -> vec3f {
  let fwd = normalize(vec3f(F.carInv[0].z, F.carInv[1].z, F.carInv[2].z)); let vr = vec3f(.86 * (F.fx2.z - 1.) * 4.5, -8.2, .5 * (F.fx2.z - 1.) * 4.5); let rel = vr - fwd * F.fx2.w; let sp = length(rel); let A = rel / sp;
  let e1 = normalize(cross(A, select(vec3f(1., 0., 0.), vec3f(0., 0., 1.), abs(A.x) > .8))); let e2 = cross(A, e1); let da = dot(d, A); let dp = d - A * da; let sn = length(dp); if (sn <= .10) { return vec3f(0.); } let phi = atan2(dot(dp, e2), dot(dp, e1)) / (2. * PI) + .5;
  let ang = 2. / (F.proj.y * F.size.y); let len = max(sp * .0125, .12); var much = 0.; var most = 0.; var at = 0.; var r = 1.;
  for (var k = 0; k < 4; k++) {
    let t = r / sn; if (t >= dist || t >= 20.) { break; } if (t > near) { let fk = f32(k); let q = F.cam.xyz + d * t; let wide = max(.0012, .8 * ang * t); let xi = phi * 230.; let col = floor(xi); let h2 = hash3(vec3f(col, fk, 9.)); let fx = (fract(xi) - (.2 + .6 * h2)) * r * (2. * PI / 230.);
      if (abs(fx) < 4. * wide) { let h1 = hash3(vec3f(col, fk, 3.)); let si = dot(q - vr * F.cam.w, A) / (len * 5.) + h1 * 31.; let h3 = hash3(vec3f(col, floor(si), fk + 20.));
      if (h3 < .6 * F.shock.z) { let fs = fract(si) * 5.; let along = smoothstep(0., .3, fs) * smoothstep(1., .3, fs) * (.85 + .15 * sin(fs * 17. + h1 * 40.));
        let a = exp(-fx * fx / (wide * wide)) * along * min(1., .0022 / wide) * (.35 + h3) * smoothstep(20., 6., t) * smoothstep(.10, .42, sn); much += a; if (a > most) { most = a; at = t; } } } }
    r *= 2.;
  }
  if (much <= 0.) { return vec3f(0.); } var lit = irr(vec3f(0., 1., 0.)) * .95 + F.sunColor.rgb * (.06 + .5 * pow(max(dot(d, F.sun.xyz), 0.), 6.)); if (F.more.x > .01) { let q = (F.carInv * vec4f(F.cam.xyz + d * at, 1.)).xyz; lit += vec3f(1., .80, .54) * min((lampAt(q, 0) * F.carInv[0].w + lampAt(q, 1) * F.carInv[1].w) * .05, .45) * F.more.x; } return lit * much * .42;
}
