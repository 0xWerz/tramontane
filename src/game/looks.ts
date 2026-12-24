/**
 * Graphics modes. Maximum is the picture as it was made and is what everybody starts with; nothing ever changes it behind the player's back.
 * The lighter ones are for slower computers: fewer pixels, thinner and nearer grass, trees that turn into flat cut-outs sooner, cheaper light.
 */
export interface Look { name: string; /** Share of the screen's pixels along each side. */ scale: number; /** Sides of the car's surroundings re-photographed each frame, for its reflections. */ live: number; /** Textures at half size, a quarter of the memory. Takes effect when the game loads. */ small: boolean;
  /** Read by the renderer and the shaders. grass: how thick. reach, fade: where grass ends and where it starts to thin, metres. detail: how far away full models are kept, as a share. shadow: samples looking for an edge. fog: steps through the haze. ao: directions searched for corners that hide the sky, 0 for none. ssr: mirror reflections on smooth things. */
  set: { /** Trees and hedges in the reflections draw as many leaves as make each this many pixels wide, and in shadows as many as the sun can tell apart; 0: whole models. */ card: number; /** How many times slower than at Maximum the shadow maps of trees and walls take turns. */ idle: number; /** 1: lighter cars, and only the pieces of them that face the camera. */ lite: number; /** Blades of grass under this many pixels tall do with three triangles; 0: all have seven. */ mid: number; /** 1: what stands behind a hill is not drawn. */ hill: number; /** 1: leaves that cannot be seen from this side of a tree are not drawn. */ side: number; grass: number; reach: number; fade: number; detail: number; shadow: number; fog: number; ao: number; ssr: number } }
export const LOOKS: Record<string, Look> = {
  max: { name: 'Maximum', scale: 1, live: 2, small: false, set: { card: 0, idle: 1, lite: 0, mid: 0, hill: 0, side: 0, grass: 1, reach: 218, fade: 160, detail: 1, shadow: 9, fog: 22, ao: 3, ssr: 1 } },
  high: { name: 'High', scale: .85, live: 2, small: false, set: { card: 3, idle: 2, lite: 1, mid: 24, hill: 1, side: 1, grass: .8, reach: 180, fade: 130, detail: .85, shadow: 7, fog: 16, ao: 2, ssr: 1 } },
  medium: { name: 'Medium', scale: .7, live: 1, small: false, set: { card: 3, idle: 2, lite: 1, mid: 24, hill: 1, side: 1, grass: .55, reach: 130, fade: 90, detail: .7, shadow: 5, fog: 12, ao: 2, ssr: 0 } },
  low: { name: 'Low', scale: .55, live: .5, small: true, set: { card: 3, idle: 2, lite: 1, mid: 24, hill: 1, side: 1, grass: .32, reach: 85, fade: 55, detail: .5, shadow: 4, fog: 8, ao: 1, ssr: 0 } },
  lowest: { name: 'Lowest', scale: .4, live: .25, small: true, set: { card: 3, idle: 2, lite: 1, mid: 24, hill: 1, side: 1, grass: .16, reach: 50, fade: 30, detail: .35, shadow: 3, fog: 6, ao: 0, ssr: 0 } } };
/** What the textures were actually loaded as, so the settings can say when a reload would change them. */
export const loaded = { small: false };
