import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const b=await chromium.launch({channel:'msedge',headless:true})
try{
const p=await b.newPage({viewport:{width:1440,height:930}})
p.setDefaultTimeout(14000)
const errors=[]
p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const click=async name=>p.getByText(name,{exact:true}).first().click()
const check=async name=>p.getByText(name,{exact:true}).first().waitFor()
const shot=async name=>{assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await p.screenshot({path:'.run/'+name+'.png'})}
const base='http://127.0.0.1:5173/'
for(const [path,phrase] of [['','Start with a simulation'],['lab','No environments yet'],['experiments/history','No experiments on this page.'],['soc/alerts','No records on this page.'],['soc/incidents','No records on this page.'],['benchmarks','No suites on this page.'],['forensics','No collections on this page.'],['investigator','No collections on this page. Preserve and verify evidence in Forensics Center.']]){
 await p.goto(base+path)
 await check(phrase)
 if(!path)await shot('after13/empty')
}
assert.deepEqual(errors,[])
await p.route('**/overview?*',route=>route.abort())
await p.goto(base)
await check('Overview unavailable')
await shot('after13/offline')
await p.unroute('**/overview?*')
await click('Try again')
await check('Start with a simulation')
assert(errors.every(x=>x.includes('ERR_FAILED')))
console.log('Eight empty views and disconnected overview recovery passed')
}finally{await b.close()}
