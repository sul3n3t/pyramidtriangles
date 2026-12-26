import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

// The endpoints in pyramidtriangles/web/web.py. `npm run dev` passes them on to the running program.
const endpoints = ['brightness', 'cycle_time', 'playlist', 'show_knob', 'shows', 'speed', 'status'];

export default defineConfig({
  plugins: [svelte(), tailwindcss()],
  build: {
    outDir: 'build',
    rolldownOptions: {
      output: {
        // The build is committed, so keep the same file names instead of adding a hash of the contents.
        entryFileNames: 'assets/[name].js',
        assetFileNames: 'assets/[name][extname]',
      },
    },
  },
  server: {
    proxy: Object.fromEntries(endpoints.map((name) => [`/${name}`, 'http://localhost:9990'])),
  },
});
