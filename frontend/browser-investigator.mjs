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
const shot=async name=>{assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)); await p.screenshot({path:'.run/'+name+'.png'})}
const save=async (button,file)=>{const [d]=await Promise.all([p.waitForEvent('download'),click(button)]);await d.saveAs('.run/output/pdf/'+file);console.log(d.suggestedFilename())}
p.setDefaultTimeout(120000)
const base='http://127.0.0.1:5173/'
const collection='b52fadfc-8236-49bc-890b-e199172b550b'
await p.goto(base+'investigator')
await p.getByLabel('Incident filter').selectOption('55fc5d66-52ed-42a7-a187-417a12a4f166')
await click(collection)
await check('qwen3-vl:4b-instruct')
const submit=async q=>{
 const response=p.waitForResponse(r=>r.url().endsWith('/investigator')&&r.request().method()==='POST')
 await p.getByLabel('Question',{exact:true}).fill(q)
 await click('Ask local model')
 const m=await (await response).json()
 assert(m.id)
 const req=await p.waitForResponse(async r=>r.url().includes('/investigator?collection=')&&(await r.json()).some(x=>x.id===m.id&&x.status!=='RUNNING'))
 const answer=(await req.json()).find(x=>x.id===m.id)
 console.log(answer.status,answer.id,answer.answer.insufficient,answer.answer.claims?.map(f=>f.field+'='+f.value))
 await p.getByRole('article').filter({hasText:q}).first().waitFor()
 return answer
}
const a=await submit('Summarize the gateway operation. Give the operation action and outcome.')
if(a.status==='COMPLETED'){
 const block=p.getByRole('article').filter({hasText:a.question}).first()
 await block.scrollIntoViewIfNeeded()
 await shot('ai-answer')
 for(const [button,file] of [['Forensic PDF with AI findings','investigation.pdf'],['Findings JSON','investigation.json']]){
 const [d]=await Promise.all([p.waitForEvent('download'),block.getByText(button).click()])
 await d.saveAs('.run/output/pdf/'+file)
 }
 if(a.answer.claims.length){
 await block.getByText(/Open evidence/).first().click()
 await check('Evidence Details')
 await p.getByText(a.answer.claims[0].id,{exact:false}).first().waitFor()
 await p.goto(base+'investigator/'+collection)
 }
}
const miss=await submit('Which email address received the finance report?')
await p.getByLabel('Use dark theme').click()
await p.setViewportSize({width:375,height:860})
await p.getByRole('article').filter({hasText:miss.question}).first().scrollIntoViewIfNeeded()
await shot('ai-mobile')
for(const width of [375,1440]){
 await p.setViewportSize({width,height:860})
 if(width===1440)await p.getByLabel('Use light theme').click()
 for(const path of ['','lab','agent','protection','experiments','soc','soc/incidents/55fc5d66-52ed-42a7-a187-417a12a4f166','analytics','benchmarks','benchmarks/96e3f022-a79f-4cfd-a591-261ef568ffbe','forensics','forensics/'+collection,'investigator','investigator/'+collection,'status','project']){
 await p.goto(base+path)
 await p.locator('h1').first().waitFor({timeout:12000})
 await p.waitForLoadState('networkidle',{timeout:15000})
 const [title,w]=await p.evaluate(()=>[document.querySelector('h1').textContent,document.documentElement.scrollWidth])
 console.log(path,title,w)
 assert(w<=width)
 if(path==='investigator/'+collection)await shot('investigator-'+width)
 }
}
assert.deepEqual(errors,[])
}finally{await b.close()}
