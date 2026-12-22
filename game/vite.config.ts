import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

// Вся игра собирается в один файл builds/web/index.html: его можно открыть двойным щелчком.
export default defineConfig({
  base: './',
  plugins: [viteSingleFile()],
  build: {
    outDir: 'builds/web',
    assetsInlineLimit: Number.MAX_SAFE_INTEGER,
    chunkSizeWarningLimit: 4000,
  },
})
