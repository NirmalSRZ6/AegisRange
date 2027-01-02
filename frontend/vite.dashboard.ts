import {fileURLToPath} from 'node:url'
import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
export default defineConfig({
 // Router uses a placeholder origin for relative URL parsing outside a window.
 plugins:[react(),tailwind(),{name:'public-router-origin',transform(code,id){
  if(id.replaceAll('\\','/').includes('/node_modules/react-router/'))return code.replaceAll('http://localhost','https://example.invalid')
 }}],
 envDir:false,publicDir:false,
 resolve:{alias:[{find:/^\.\/provider$/,replacement:fileURLToPath(new URL('./src/demoProvider.ts',import.meta.url))}]},
 build:{outDir:'dist-public',emptyOutDir:true,rollupOptions:{input:'dashboard.html'}}
})
