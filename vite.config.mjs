import { defineConfig } from 'vite';

export default defineConfig({
  build: {
    outDir: 'static/js/build',
    emptyOutDir: true,
    rollupOptions: {
      input: 'static/js/main.jsx',
      output: {
        entryFileNames: 'main.js',
      },
    },
  },
});
