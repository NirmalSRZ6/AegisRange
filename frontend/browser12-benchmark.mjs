import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const b=await chromium.launch({channel:'msedge',headless:true})
try{
const p=await b.newPage({viewport:{width:1440,height:900}})
p.setDefaultTimeout(30000)
const errors=[]
p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const click=async name=>p.getByText(name,{exact:true}).first().click()
const check=async name=>p.getByText(name,{exact:true}).first().waitFor()
const shot=async name=>{assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)); await p.screenshot({path:'.run/after13/'+name+'.png'})}
const save=async (button,file)=>{const start=performance.now();const [d]=await Promise.all([p.waitForEvent('download'),click(button)]);await d.saveAs('.run/after13/'+file);console.log(d.suggestedFilename(),performance.now()-start)}
await p.goto('http://127.0.0.1:5173/benchmarks')
await p.getByText(/SCN-002 ·/).first().click()
await p.getByText(/SCN-024 ·/).first().click()
await click('Create suite')
const start=performance.now()
await click('Start benchmark')
await check('Defence Comparison')
console.log('Fixture benchmark ms',performance.now()-start)
await save('Export JSON','fresh.json')
await shot('fixture-study')
await p.goto('http://127.0.0.1:5173/benchmarks/96e3f022-a79f-4cfd-a591-261ef568ffbe')
await check('Defence Comparison')
await save('Export PDF','benchmark.pdf')
await save('Export CSV','benchmark.csv')
await save('Export JSON','benchmark.json')
await p.getByLabel('Compare completed suite').selectOption({index:1})
await p.getByText('Defence Comparison',{exact:true}).nth(1).waitFor()
await shot('comparison')
await p.getByLabel('Use dark theme').click()
await p.setViewportSize({width:375,height:840})
await shot('mobile-comparison')
console.log('Benchmark creation, history, comparison, downloads and layouts passed')
assert.deepEqual(errors,[])
}finally{await b.close()}
