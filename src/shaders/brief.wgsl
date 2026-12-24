// Shadow maps in brief: for every small patch of a map, the depth of what lies furthest from the sun and nearest to it, anywhere within reach of that patch.
// Most of the picture is wholly in the light or wholly in the shade, and one look here says so, where the full map would be read a couple of dozen times to find the same thing.
@group(0) @binding(0) var map: texture_depth_2d;
@group(0) @binding(1) var dst: texture_storage_2d<rg32float, write>;
@group(0) @binding(2) var src: texture_2d<f32>;
override SIDE: i32 = 8; override REACH: i32 = 1; override OX: i32 = 0; override OY: i32 = 0; // a patch is this many texels each way, and is widened by this many patches all round; where in the shared picture it goes
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let o = vec2i(g.xy) * SIDE; var lo = 2.; var hi = -1.; for (var y = 0; y < SIDE; y++) { for (var x = 0; x < SIDE; x++) { let z = textureLoad(map, o + vec2i(x, y), 0); lo = min(lo, z); hi = max(hi, z); } } textureStore(dst, g.xy, vec4f(lo, hi, 0., 0.)); }
@compute @workgroup_size(8, 8) fn widen(@builtin(global_invocation_id) g: vec3u) { let m = vec2i(textureDimensions(src)) - 1; var lo = 2.; var hi = -1.; for (var y = -REACH; y <= REACH; y++) { for (var x = -REACH; x <= REACH; x++) { let z = textureLoad(src, clamp(vec2i(g.xy) + vec2i(x, y), vec2i(0), m), 0).xy; lo = min(lo, z.x); hi = max(hi, z.y); } } textureStore(dst, vec2i(g.xy) + vec2i(OX, OY), vec4f(lo, hi, 0., 0.)); }
