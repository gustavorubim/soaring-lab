import { defineConfig } from 'electron-vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  main: { define: { __SL_REPO__: JSON.stringify(process.env.SOARING_LAB_REPOSITORY || 'gustavorubim/soaring-lab') } },
  preload: {},
  renderer: { plugins: [react()] },
})
