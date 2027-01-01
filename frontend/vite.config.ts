import {defineConfig} from 'vitest/config'
import {loadEnv} from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig(({mode})=>{
  const env=loadEnv(mode,'..','')
  const origin=env.FRONTEND_ORIGIN || 'http://127.0.0.1:5173'
  const port=Number(env.BACKEND_PORT || 8000)
  if(!/^http:\/\/(127\.0\.0\.1|localhost):[1-9]\d{3,4}$/.test(origin) || !Number.isInteger(port) || port<1024 || port>65535) throw Error('Invalid local configuration')
  return {
    plugins:[react(),tailwind()],
    define:{'import.meta.env.VITE_API':JSON.stringify('http://127.0.0.1:'+port)},
    server:{host:'127.0.0.1',port:Number(new URL(origin).port),strictPort:true},
    test:{environment:'jsdom',setupFiles:['./tests/setup.ts'],maxWorkers:2}
  }
})
