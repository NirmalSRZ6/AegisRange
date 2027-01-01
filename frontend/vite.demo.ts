import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins:[react()], publicDir:false, envDir:false,
  build:{outDir:'../.run/showcase',emptyOutDir:false,assetsInlineLimit:0,
    rollupOptions:{input:'demo.html',output:{entryFileNames:'showcase.js',assetFileNames:asset=>asset.names[0]?.endsWith('.css')?'showcase.css':'[name][extname]'}}}
})
