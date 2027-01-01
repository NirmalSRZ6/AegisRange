import {spawn} from 'node:child_process'
import {mkdirSync,writeFileSync,readFileSync,existsSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {randomUUID} from 'node:crypto'

process.chdir(fileURLToPath(new URL('../',import.meta.url)))
const mode=process.argv[2]
const signal=fileURLToPath(new URL('../.run/stop',import.meta.url))
mkdirSync('.run',{recursive:true})
if(mode==='stop'){
  writeFileSync(signal,randomUUID())
  console.log('Sent stop request to AegisRange launchers in this folder.')
  process.exit(0)
}
const read=()=>existsSync(signal)?readFileSync(signal,'utf8'):''
const initial=read()
let backend,frontend,stopping=false
const watch=setInterval(()=>{if(read()!==initial) shutdown()},350)
async function shutdown(code=0){
  if(stopping)return
  stopping=true
  clearInterval(watch)
  process.exitCode=code
  backend?.stdin.end()
  await frontend?.close()
}
process.on('SIGINT',()=>shutdown())
process.on('SIGTERM',()=>shutdown())
try {
  if(mode!=='frontend'){
    const env=mode==='demo'?Object.fromEntries(Object.entries(process.env).filter(([k])=>['PATH','SYSTEMROOT','WINDIR','TEMP','TMP'].includes(k.toUpperCase()))):process.env
    backend=spawn('.venv/Scripts/python.exe',mode==='demo'?['-I','../demo/viewer.py']:['run.py'],{cwd:'backend',env,stdio:['pipe','inherit','inherit']})
    backend.on('error',err=>{console.error(err);shutdown(1)})
    backend.on('exit',code=>shutdown(code??1))
  }
  delete process.env.AEGIS_ENDPOINT_SESSION
  if(mode!=='backend'&&mode!=='demo'){
    process.chdir('frontend')
    const {createServer}=await import('../frontend/node_modules/vite/dist/node/index.js')
    frontend=await createServer()
    if(stopping) await frontend.close()
    else {
      await frontend.listen()
      frontend.printUrls()
    }
  }
}catch(error){console.error(error);await shutdown(1)}
