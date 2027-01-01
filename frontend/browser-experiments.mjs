import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const b=await chromium.launch({channel:'msedge',headless:true})
try{
const p=await b.newPage({viewport:{width:1366,height:850}})
const errors=[]
p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const click=async name=>p.getByText(name,{exact:true}).first().click()
await p.goto('http://127.0.0.1:5173/experiments')
await p.getByText('25 scenarios').waitFor()
await p.getByLabel('Search scenarios').fill('SCN-022')
await click('Configure SCN-022 →')
await click('Create experiment')
await click('Run experiment')
await p.getByText('COMPLETED',{exact:true}).waitFor()
await p.getByText(/Trial 1 · LEGITIMATE/).waitFor()
const [download]=await Promise.all([p.waitForEvent('download'),click('Export JSON')])
assert.equal(download.suggestedFilename(),'experiment.json')
await p.screenshot({path:'.run/scenarios.png',fullPage:true})
await click('Experiment History')
await p.getByText(/SCN-022 · Deterministic/).first().waitFor()
await p.setViewportSize({width:375,height:812})
assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
assert.deepEqual(errors,[])
console.log('Library, runner, outcome, export and mobile history passed')
}finally{await b.close()}
