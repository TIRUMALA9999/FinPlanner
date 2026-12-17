import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react()],
  test: {
  environment: 'jsdom',
  globals: true,
  setupFiles: './src/test/setup.js',
  coverage: {
    provider: 'v8',
    include: ['src/**/*.{js,jsx}'],
    exclude: ['src/**/*.test.{js,jsx}', 'src/test/**', 'src/main.jsx'],
  },
},
})