import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// pages.iyouwc.cn 专用精简 Viewer
// base: '/' 根域名部署，资源引用 /assets/xxx.js
export default defineConfig({
  plugins: [react()],
  base: '/',
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
  },
})
