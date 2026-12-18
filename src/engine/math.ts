// Allocation-free maths. Every function writes to `out`; matrices are column-major, as WGSL expects.
export type Mat4 = Float32Array;
export type Vec3 = Float32Array;
export type Quat = Float32Array;

export const vec3 = (x = 0, y = 0, z = 0): Vec3 => new Float32Array([x, y, z]);
export const quat = (): Quat => new Float32Array([0, 0, 0, 1]);
export const mat4 = (): Mat4 => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; };

export const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Frame-rate independent approach factor: the same feel at 30 or 240 fps. */
export const damp = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);

export const set3 = (o: Vec3, x: number, y: number, z: number) => { o[0] = x; o[1] = y; o[2] = z; return o; };
export const add3 = (o: Vec3, a: Vec3, b: Vec3) => set3(o, a[0] + b[0], a[1] + b[1], a[2] + b[2]);
export const sub3 = (o: Vec3, a: Vec3, b: Vec3) => set3(o, a[0] - b[0], a[1] - b[1], a[2] - b[2]);
export const mad3 = (o: Vec3, a: Vec3, b: Vec3, s: number) => set3(o, a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s);
export const scale3 = (o: Vec3, a: Vec3, s: number) => set3(o, a[0] * s, a[1] * s, a[2] * s);
export const mix3 = (o: Vec3, a: Vec3, b: Vec3, t: number) => set3(o, lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t));
export const dot3 = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const len3 = (a: Vec3) => Math.sqrt(dot3(a, a));
export const dist3 = (a: Vec3, b: Vec3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
export const norm3 = (o: Vec3, a: Vec3) => { const l = len3(a); return l > 1e-8 ? scale3(o, a, 1 / l) : set3(o, 0, 0, 0); };
export const cross3 = (o: Vec3, a: Vec3, b: Vec3) =>
  set3(o, a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]);

/** Reversed-Z perspective with an infinite far plane: near maps to 1, infinity to 0. Keeps precision across a whole city. */
export function perspective(o: Mat4, fovY: number, aspect: number, near: number): Mat4 {
  const f = 1 / Math.tan(fovY / 2);
  o.fill(0); o[0] = f / aspect; o[5] = f; o[11] = -1; o[14] = near;
  return o;
}

/** Right-handed orthographic projection, also reversed-Z, for shadow cascades. */
export function ortho(o: Mat4, l: number, r: number, b: number, t: number, n: number, f: number): Mat4 {
  o.fill(0);
  o[0] = 2 / (r - l); o[5] = 2 / (t - b); o[10] = 1 / (f - n);
  o[12] = -(r + l) / (r - l); o[13] = -(t + b) / (t - b); o[14] = f / (f - n); o[15] = 1;
  return o;
}

export function lookAt(o: Mat4, eye: Vec3, at: Vec3, up: Vec3): Mat4 {
  let zx = eye[0] - at[0], zy = eye[1] - at[1], zz = eye[2] - at[2];
  let l = 1 / (Math.hypot(zx, zy, zz) || 1); zx *= l; zy *= l; zz *= l;
  let xx = up[1] * zz - up[2] * zy, xy = up[2] * zx - up[0] * zz, xz = up[0] * zy - up[1] * zx;
  l = 1 / (Math.hypot(xx, xy, xz) || 1); xx *= l; xy *= l; xz *= l;
  const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
  o[0] = xx; o[1] = yx; o[2] = zx; o[3] = 0; o[4] = xy; o[5] = yy; o[6] = zy; o[7] = 0;
  o[8] = xz; o[9] = yz; o[10] = zz; o[11] = 0;
  o[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
  o[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
  o[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]); o[15] = 1;
  return o;
}

/** o = a * b. Safe when `o` aliases either input. */
export function mul4(o: Mat4, a: Mat4, b: Mat4): Mat4 {
  const a00 = a[0], a01 = a[1], a02 = a[2], a03 = a[3], a10 = a[4], a11 = a[5], a12 = a[6], a13 = a[7];
  const a20 = a[8], a21 = a[9], a22 = a[10], a23 = a[11], a30 = a[12], a31 = a[13], a32 = a[14], a33 = a[15];
  for (let i = 0; i < 16; i += 4) {
    const x = b[i], y = b[i + 1], z = b[i + 2], w = b[i + 3];
    o[i] = a00 * x + a10 * y + a20 * z + a30 * w; o[i + 1] = a01 * x + a11 * y + a21 * z + a31 * w;
    o[i + 2] = a02 * x + a12 * y + a22 * z + a32 * w; o[i + 3] = a03 * x + a13 * y + a23 * z + a33 * w;
  }
  return o;
}

export function invert4(o: Mat4, m: Mat4): Mat4 {
  const b00 = m[0] * m[5] - m[1] * m[4], b01 = m[0] * m[6] - m[2] * m[4], b02 = m[0] * m[7] - m[3] * m[4];
  const b03 = m[1] * m[6] - m[2] * m[5], b04 = m[1] * m[7] - m[3] * m[5], b05 = m[2] * m[7] - m[3] * m[6];
  const b06 = m[8] * m[13] - m[9] * m[12], b07 = m[8] * m[14] - m[10] * m[12], b08 = m[8] * m[15] - m[11] * m[12];
  const b09 = m[9] * m[14] - m[10] * m[13], b10 = m[9] * m[15] - m[11] * m[13], b11 = m[10] * m[15] - m[11] * m[14];
  const d = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
  const [m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15] = m as unknown as number[];
  o[0] = (m5 * b11 - m6 * b10 + m7 * b09) * d; o[1] = (m2 * b10 - m1 * b11 - m3 * b09) * d;
  o[2] = (m13 * b05 - m14 * b04 + m15 * b03) * d; o[3] = (m10 * b04 - m9 * b05 - m11 * b03) * d;
  o[4] = (m6 * b08 - m4 * b11 - m7 * b07) * d; o[5] = (m0 * b11 - m2 * b08 + m3 * b07) * d;
  o[6] = (m14 * b02 - m12 * b05 - m15 * b01) * d; o[7] = (m8 * b05 - m10 * b02 + m11 * b01) * d;
  o[8] = (m4 * b10 - m5 * b08 + m7 * b06) * d; o[9] = (m1 * b08 - m0 * b10 - m3 * b06) * d;
  o[10] = (m12 * b04 - m13 * b02 + m15 * b00) * d; o[11] = (m9 * b02 - m8 * b04 - m11 * b00) * d;
  o[12] = (m5 * b07 - m4 * b09 - m6 * b06) * d; o[13] = (m0 * b09 - m1 * b07 + m2 * b06) * d;
  o[14] = (m13 * b01 - m12 * b03 - m14 * b00) * d; o[15] = (m8 * b03 - m9 * b01 + m10 * b00) * d;
  return o;
}

export function quatAxis(o: Quat, x: number, y: number, z: number, angle: number): Quat {
  const s = Math.sin(angle / 2); o[0] = x * s; o[1] = y * s; o[2] = z * s; o[3] = Math.cos(angle / 2); return o;
}
export function mulQ(o: Quat, a: Quat, b: Quat): Quat {
  const ax = a[0], ay = a[1], az = a[2], aw = a[3], bx = b[0], by = b[1], bz = b[2], bw = b[3];
  o[0] = aw * bx + ax * bw + ay * bz - az * by; o[1] = aw * by - ax * bz + ay * bw + az * bx;
  o[2] = aw * bz + ax * by - ay * bx + az * bw; o[3] = aw * bw - ax * bx - ay * by - az * bz;
  return o;
}
/** Shortest-path normalised lerp: cheaper than slerp and indistinguishable at animation step sizes. */
export function nlerpQ(o: Quat, a: Quat, b: Quat, t: number): Quat {
  const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -t : t, r = 1 - t;
  const x = a[0] * r + b[0] * s, y = a[1] * r + b[1] * s, z = a[2] * r + b[2] * s, w = a[3] * r + b[3] * s;
  const l = 1 / Math.hypot(x, y, z, w); o[0] = x * l; o[1] = y * l; o[2] = z * l; o[3] = w * l; return o;
}
export function rotQ(o: Vec3, q: Quat, v: Vec3): Vec3 {
  const tx = 2 * (q[1] * v[2] - q[2] * v[1]), ty = 2 * (q[2] * v[0] - q[0] * v[2]), tz = 2 * (q[0] * v[1] - q[1] * v[0]);
  return set3(o, v[0] + q[3] * tx + q[1] * tz - q[2] * ty, v[1] + q[3] * ty + q[2] * tx - q[0] * tz, v[2] + q[3] * tz + q[0] * ty - q[1] * tx);
}
/** Rotation + translation + uniform scale to matrix. */
export function compose(o: Mat4, q: Quat, p: Vec3, s = 1): Mat4 {
  const x = q[0], y = q[1], z = q[2], w = q[3];
  o[0] = (1 - 2 * (y * y + z * z)) * s; o[1] = 2 * (x * y + z * w) * s; o[2] = 2 * (x * z - y * w) * s; o[3] = 0;
  o[4] = 2 * (x * y - z * w) * s; o[5] = (1 - 2 * (x * x + z * z)) * s; o[6] = 2 * (y * z + x * w) * s; o[7] = 0;
  o[8] = 2 * (x * z + y * w) * s; o[9] = 2 * (y * z - x * w) * s; o[10] = (1 - 2 * (x * x + y * y)) * s; o[11] = 0;
  o[12] = p[0]; o[13] = p[1]; o[14] = p[2]; o[15] = 1; return o;
}
