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

const sizes=[[1920,1080],[1536,864],[1366,768],[1280,720],[1024,768],[768,1024],[430,932],[390,844],[375,812],[360,800]]
const paths=["","lab","experiments","experiments/run/SCN-002","experiments/history","experiments/details/51248a07-f562-4436-b484-d1afc4d921ae","agent","protection","soc","soc/events","soc/alerts","soc/incidents","soc/incidents/55fc5d66-52ed-42a7-a187-417a12a4f166","analytics","benchmarks","benchmarks/96e3f022-a79f-4cfd-a591-261ef568ffbe","forensics","forensics/b52fadfc-8236-49bc-890b-e199172b550b","investigator","investigator/b52fadfc-8236-49bc-890b-e199172b550b","status","project"]
const base='http://127.0.0.1:5173/'
const api=async url=>(await p.request.get('http://127.0.0.1:8000/api/v1/'+url)).json()
paths.push('soc/alerts/'+(await api('soc/alerts'))[0].id,'endpoint','settings','reports')
const report=[]
p.on('request',r=>{if(!['127.0.0.1',''].includes(new URL(r.url()).hostname))errors.push(r.url())})
p.on('response',r=>{if(r.status()>=400)errors.push(r.url())})
for(const path of paths){
 await p.goto(base+path)
 await p.locator('h1').first().waitFor()
 await p.waitForLoadState('networkidle')
 for(const [width,height] of sizes){
 await p.setViewportSize({width,height})
 const row=await p.evaluate(()=>{
 const controls=Array.from(document.querySelectorAll('button,a,input,select,textarea,summary')).filter(e=>e.offsetWidth)
 const unlabeled=controls.filter(e=>!(e.innerText?.trim()||e.getAttribute('aria-label')||e.labels?.length||e.getAttribute('title')||e.closest('label'))).map(e=>e.outerHTML.slice(0,90))
 const overflow=document.documentElement.scrollWidth-innerWidth
 const cut=Array.from(document.querySelectorAll('h1,h2,h3,button,.plot em,.guide span,summary')).filter(e=>e.offsetWidth&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!=='inline').map(e=>e.innerText.slice(0,40))
 return {overflow,unlabeled,cut}
 })
 report.push({width,height,path,...row})
 if(row.overflow||row.unlabeled.length||row.cut.length)console.log(path,width,JSON.stringify(row).slice(0,200))
 if((width===375||width===1536)&&['','lab','experiments/history','soc/events','endpoint','agent','analytics',paths[12],paths[17]].includes(path))await p.screenshot({path:'.run/after13/layout-'+paths.indexOf(path)+'-'+width+'.png'})
 }
 if(!path){await p.getByLabel('Use dark theme').click();await p.waitForTimeout(280);await shot('after13/mobile-dark');await p.setViewportSize({width:1536,height:864});await shot('after13/dark');await p.getByLabel('Use light theme').click()}
}
const fs=await import('node:fs')
fs.writeFileSync('.run/after13/layout.json',JSON.stringify({report,errors},null,2))
console.log('Checked',report.length,'layouts. Issues',report.filter(r=>r.overflow||r.unlabeled.length||r.cut.length).length,'errors',errors)
assert(!report.some(r=>r.overflow||r.cut.length||r.unlabeled.length))
assert.deepEqual(errors,[])
}finally{await b.close()}
