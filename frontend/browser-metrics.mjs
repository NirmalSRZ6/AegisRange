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
p.setDefaultTimeout(25000)
await p.goto('http://127.0.0.1:5173/analytics')
if(process.argv.includes('--train')){
await p.getByLabel('Dataset seed').fill('34833')
await p.getByLabel('Tree limit').fill('24')
await click('Train model')
await check('Evaluate frozen model')
await click('Evaluate frozen model')
}else await click('Evaluations')
await check('Held-out performance')
await p.getByLabel('Detector source').selectOption('behaviour')
await p.getByLabel('Evaluation',{exact:true}).selectOption({index:1})
await shot('after13/metrics')
await p.getByText('Errors by family').click()
const [file]=await Promise.all([p.waitForEvent('download'),click('Export JSON')])
await file.saveAs('.run/after13/evaluation.json')
console.log('Evaluation',await p.locator('.heat').innerText())
await p.setViewportSize({width:360,height:800})
await shot('after13/metrics-small')
await click('Models')
await p.getByLabel('Model version',{exact:true}).selectOption({index:1})
await check('Evaluate frozen model')
assert.deepEqual(errors,[])
}finally{await b.close()}
