import {read,validate,keys} from '../demo/seal.mjs'
import {readFileSync,writeFileSync,mkdirSync,renameSync,readdirSync,lstatSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const out='dist-public'
const readFile=file=>{
 assert(lstatSync(file).isFile())
 return readFileSync(file)
}
const hashes=JSON.parse(readFile('../demo/inventory.json'))
validate(read('../demo/dashboard'))
renameSync(out+'/dashboard.html',out+'/index.html')
mkdirSync(out+'/data')
for(const name of keys){
 const bytes=readFile('../demo/dashboard/'+name+'.json')
 assert.equal(createHash('sha256').update(bytes).digest('hex'),hashes[name])
 writeFileSync(out+'/data/'+name+'.json',bytes)
}
const licenses=['react','react-dom','scheduler','react-router','react-router-dom','lucide-react','tailwindcss','cookie','set-cookie-parser']
writeFileSync(out+'/notices.txt',licenses.map(n=>{
 const dir='node_modules/'+n+'/'
 return n+'\n'+readFile(dir+readdirSync(dir).find(f=>/^license(\.md|\.txt)?$/i.test(f)))
}).join('\n'))
assert.deepEqual(readdirSync(out).sort(),['assets','data','index.html','notices.txt'])
assert(readFile(out+'/index.html').includes('Content-Security-Policy'))
let total=0
for(const file of readdirSync(out,{recursive:true})){
 const path=out+'/'+file
 if(lstatSync(path).isDirectory())continue
 const bytes=readFile(path)
 assert(/\.(?:svg|html|txt|json|css|js)$/.test(file))
 const bad=bytes.toString().match(/localhost|127\.0\.0\.1|\/api\/v1|file:\/\/|[a-z]:\\users\\|sourceMappingURL|new WebSocket|ml\/training|Live inference available|system\/status|Activate monitoring|BEGIN PRIVATE KEY|\.sqlite|11434/i)
 assert(!bad,file+' contains '+bad?.[0])
 total+=bytes.length
}
console.log('Validated public dashboard',keys.length,'verified datasets,',total,'bytes')
