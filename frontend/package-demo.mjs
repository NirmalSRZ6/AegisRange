// Publish only these named files. Never publish the working directory or .run.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,mkdirSync,readdirSync,lstatSync} from 'node:fs'
import assert from 'node:assert/strict'

const read=file=>{
 const info=lstatSync(file)
 assert(info.isFile()&&info.nlink===1&&info.size<800000,'Unexpected asset')
 return readFileSync(file)
}
const raw=read('../demo/recordings.json')
const digest=createHash('sha256').update(raw).digest('hex')
assert.equal(digest,'cdf10b28ee5e453b9541bad8acf531f1a64de83bba4865389ce1df26dbb8f8bc')
const files=new Map([['sample.json',raw],['report.json',raw]])
for(const name of ['demo.html','showcase.js','showcase.css','mark.svg']){
 const bytes=read('../.run/showcase/'+name)
 assert(!/localhost|127\.0\.0\.1|\/api\/v1|file:\/\/|[a-z]:\\users\\|sourceMappingURL/i.test(bytes.toString()))
 files.set(name==='demo.html'?'index.html':name,bytes)
}
assert(files.get('showcase.js').includes(digest))
assert(files.get('index.html').includes('Content-Security-Policy'))
const notices=['react','react-dom','scheduler'].map(n=>n+'\n'+read('node_modules/'+n+'/LICENSE')).join('\n')
files.set('notices.txt',Buffer.from(notices))
const out='dist-public'
mkdirSync(out,{recursive:true})
assert(lstatSync(out).isDirectory())
for(const n of readdirSync(out))assert(files.has(n)&&lstatSync(out+'/'+n).isFile()&&lstatSync(out+'/'+n).nlink===1,'Unexpected file in demo output')
for(const [name,value] of files)writeFileSync(out+'/'+name,value)
assert.deepEqual(readdirSync(out).sort(),[...files.keys()].sort())
console.log('Static viewer verified', [...files.keys()],digest)
