import {chromium} from 'playwright-core'
import {mkdirSync,writeFileSync} from 'node:fs'
const dir='.run/'+process.argv[2]
mkdirSync(dir,{recursive:true})
const b=await chromium.launch({channel:'msedge'})
try{
const p=await b.newPage({viewport:{width:1366,height:768}})
const api='http://127.0.0.1:8000/api/v1/'
const base='http://127.0.0.1:5173/'
const result={}
for(const path of ['overview','events','benchmarks','ml/models','evidence']){
 const t=[]
 for(let n=0;n<7;n++){const start=performance.now();const r=await p.request.get(api+path);if(!r.ok())throw Error(path);await r.body();t.push(Math.round(performance.now()-start))}
 result[path]=t
}
for(const [path,selector] of [['','.plot a'],['soc/events','tbody tr:nth-child(50)'],['experiments/history','.entry'],['benchmarks','fieldset'],['investigator','main .choice']]){
 let requests=[]
 const rec=r=>{if(r.url().startsWith(api))requests.push(r.url().slice(api.length).split('?')[0])}
 p.on('request',rec)
 const start=performance.now()
 await p.goto(base+path)
 await p.locator(selector).first().waitFor()
 const ms=Math.round(performance.now()-start)
 await p.waitForTimeout(2400)
 result['ui/'+path]={ms,requests}
 await p.screenshot({path:dir+'/'+(path.replace('/','-')||'home')+'.png'})
 p.off('request',rec)
}
console.log(JSON.stringify(result))
writeFileSync(dir+'/timing.json',JSON.stringify(result))
}finally{await b.close()}
