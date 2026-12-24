/**
 * Graphics modes. Maximum is the picture as it was made and is what everybody starts with; nothing ever changes it behind the player's back.
 * The lighter ones are for slower computers: fewer pixels, thinner and nearer grass, trees that turn into flat cut-outs sooner, cheaper light.
 */
export interface Look { name: string; /** Share of the screen's pixels along each side. */ scale: number; /** Sides of the car's surroundings re-photographed each frame, for its reflections. */ live: number; /** Textures at half size, a quarter of the memory. Takes effect when the game loads. */ small: boolean;
  /** Read by the renderer and the shaders. grass: how thick. reach, fade: where grass ends and where it starts to thin, metres. detail: how far away full models are kept, as a share. shadow: samples looking for an edge. fog: steps through the haze. ao: directions searched for corners that hide the sky, 0 for none. ssr: mirror reflections on smooth things. lean: 1 works out haze and ambient shade for some of the points only, others in every frame, and fills in the rest. */
  set: { grass: number; reach: number; fade: number; detail: number; shadow: number; fog: number; ao: number; ssr: number; lean: number } }
export const LOOKS: Record<string, Look> = {
  max: { name: 'Maximum', scale: 1, live: 2, small: false, set: { grass: 1, reach: 218, fade: 160, detail: 1, shadow: 9, fog: 22, ao: 3, ssr: 1, lean: 0 } },
  high: { name: 'High', scale: .85, live: 2, small: false, set: { grass: .8, reach: 180, fade: 130, detail: .85, shadow: 7, fog: 16, ao: 3, ssr: 1, lean: 1 } },
  medium: { name: 'Medium', scale: .7, live: 1, small: false, set: { grass: .55, reach: 130, fade: 90, detail: .7, shadow: 5, fog: 12, ao: 2, ssr: 0, lean: 1 } },
  low: { name: 'Low', scale: .55, live: .5, small: true, set: { grass: .32, reach: 85, fade: 55, detail: .5, shadow: 4, fog: 8, ao: 1, ssr: 0, lean: 1 } },
  lowest: { name: 'Lowest', scale: .4, live: .25, small: true, set: { grass: .16, reach: 50, fade: 30, detail: .35, shadow: 3, fog: 6, ao: 0, ssr: 0, lean: 1 } } };
/** What the textures were actually loaded as, so the settings can say when a reload would change them. */
export const loaded = { small: false };
