/**
 * The car: a 1970s Datsun 240Z built to be driven hard. Where a number was measured on a real car it says so; the rest are ordinary values for a build like this.
 * Dimensions match the model on screen. Inertia: NHTSA measured a 1979 280ZX (its direct successor) at 1,295 kg: pitch 1,948, roll 360, yaw 2,058 kg m2, centre of mass 0.489 m up
 * (SAE 1999-01-1336); scaled here to 1,210 kg with driver. Air: wind-tunnel figures for a 240Z on wide arches, drag 0.433 with lift at each axle, less what an air dam was measured to cancel.
 */
export const SPEC = {
  mass: 1210, unsprung: [34, 38], front: 1.2472, rear: -1.1672, track: .765, cgz: .052, cgh: .455, pitch: 1640, yaw: 1915, roll: 338,
  spring: [42000, 46500], bar: [19000, 7000], // N/m at the spring, N/m of wheel travel difference
  bump: [2300, 2450], rebound: [4700, 4900], knee: .13, fast: .38, // damper N s/m when slow, the speed it opens up at, and how much is left beyond
  travel: [.062, -.070], stop: 420000, anti: [.035, .075],
  drag: .433 * 1.72 * .5 * 1.2, lift: [(.19 - .127) * 1.72 * .6, -.10 * 1.72 * .6],
  brakes: [1750, 800], hand: 1700, discs: [5.2, 3.6], // Nm a wheel at full pedal, thermal mass in kg
  gears: [2.87, 1.96, 1.47, 1.16, .94, .76], reverse: -2.9, final: 3.7, engine: .155, clutch: 980, efficiency: .92, idle: 900, red: 7300, cut: 7500,
  torque: [[0, 137], [1000, 215], [2000, 286], [3000, 328], [4200, 348], [5400, 341], [6400, 312], [7000, 276], [7500, 228]] as [number, number][], friction: [22, .0085], // Nm, and Nm per rpm, when off the gas
  lsd: { preload: 70, power: .42, coast: .24 }, // share of input torque turned into locking, from the ramp angles
};
