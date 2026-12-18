import { defineConfig } from 'vite';
// index.html introduces the game, play.html is the game.
export default defineConfig({ base: './', build: { target: 'esnext', assetsInlineLimit: 0, rolldownOptions: { input: { index: 'index.html', play: 'play.html' } } } });
