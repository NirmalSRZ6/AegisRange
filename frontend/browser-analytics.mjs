import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const b=await chromium.launch({channel:'msedge',headless:true})
try{
const p=await b.newPage({viewport:{width:1440,height:940}})
const errors=[]
p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const click=name=>p.getByText(name,{exact:true}).first().click()
await p.goto('http://127.0.0.1:5173/analytics')
await p.getByText(/No active model/).waitFor()
await click('Train model')
await p.getByText('Evaluate frozen model').first().waitFor({timeout:180000})
await p.screenshot({path:'.run/model.png',fullPage:true})
await click('Evaluate frozen model')
await p.getByText('Held-out performance').first().waitFor({timeout:60000})
await p.screenshot({path:'.run/performance.png',fullPage:true})
for(const format of ['CSV','JSON']){
 const [file]=await Promise.all([p.waitForEvent('download'),click('Export '+format)])
 assert(file.suggestedFilename().endsWith(format.toLowerCase()))
}
await p.getByLabel('Use dark theme').click()
await p.setViewportSize({width:375,height:840})
assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
await p.screenshot({path:'.run/analytics-mobile.png',fullPage:true})
await click('Models')
await click('Activate model')
await p.getByText(/Active model ·/).first().waitFor()
await click('Rules')
await p.getByText('Ownership failure').waitFor()
assert.deepEqual(errors,[])
console.log('Training, evaluation, export, mobile dimensions, dark theme, activation, rules passed')
}finally{await b.close()}
