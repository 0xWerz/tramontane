# Tramontane

A driving game for the browser, on its own WebGPU engine: one car, one valley, real tyre physics, real recordings, and a sky that follows the clock and the seasons.

Play it at https://tramontane.werz.xyz/play.

## Run it on your own machine

You need [Bun](https://bun.sh) and a browser with WebGPU (a recent Chrome, Edge or Safari).

```sh
bun install
bun run play
```

Then open http://localhost:4178/play.html.

## Putting it online

Every push to `main` goes live: GitHub tests it, builds it and deploys it to https://tramontane.werz.xyz (see `.github/workflows/deploy.yml`). A push that fails its tests or its build is not deployed.

## What is where

- `src/`: the game. `src/engine` draws, `src/game` plays, `src/sim` is the car's physics, `src/shaders` runs on the graphics chip.
- `server/`: the small Cloudflare Worker that serves the game and links two players in a race.
- `public/assets/`: the models, textures and sounds the game loads, already built.
- `tools/`: tests, and the scripts that build those assets from raw downloads. The raw downloads themselves are not in this repository; `tools/fetch-assets.mjs` fetches the Poly Haven ones.

## Credits

The car model, textures, plants, sky and sounds come from other people, under open licences. See [CREDITS.md](CREDITS.md).
