// 0 and 1 follow the car; 2 is the whole valley, drawn once, because the sun never moves.
fn cascadeOf(p: vec3f) -> i32 { for (var c = 0; c < 3; c++) { let q = F.cascade[c] * vec4f(p, 1.); if (all(abs(q.xy) < vec2f(.97))) { return c; } } return -1; }
/// The same, but the border between two maps is scattered over a wide strip, so it cannot be seen travelling ahead of the car.
fn cascadeSoft(p: vec3f, r: f32) -> i32 { for (var c = 0; c < 3; c++) { let q = F.cascade[c] * vec4f(p, 1.); if (all(abs(q.xy) < vec2f(.97 - select(.22, 0., c == 2) * r))) { return c; } } return -1; }
fn mapOf(c: i32) -> i32 { return i32(select(F.wear.z, F.wear.w, c == 1) + .5); }
fn shadowTap(p: vec3f, c: i32, off: vec2f, bias: f32) -> f32 { let q = F.cascade[c] * vec4f(p, 1.); let uv = vec2f(q.x * .5 + .5, .5 - q.y * .5) + off; if (c == 2) { return textureSampleCompareLevel(farMap, shadowCmp, uv, q.z + bias + .0005); } return textureSampleCompareLevel(shadowMap, shadowCmp, uv, mapOf(c), q.z + bias); }
