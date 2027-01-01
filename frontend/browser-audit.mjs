import {chromium} from 'playwright-core'
import {mkdirSync,writeFileSync} from 'node:fs'
const out='.run/'+(process.argv[2]||'before12')
mkdirSync(out,{recursive:true})
const browser=await chromium.launch({channel:'msedge'})
try{
const p=await browser.newPage({viewport:{width:1366,height:768}})
const errors=[],report=[]
p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
const base='http://127.0.0.1:5173/'
const api=async url=>(await p.request.get('http://127.0.0.1:8000/api/v1/'+url)).json()
console.log(await api('system/status'),(await api('agent/status')).service,(await api('protection/status')).state)
const paths=["","lab","experiments","experiments/run/SCN-002","experiments/history","experiments/details/51248a07-f562-4436-b484-d1afc4d921ae","agent","protection","soc","soc/events","soc/alerts","soc/incidents","soc/incidents/55fc5d66-52ed-42a7-a187-417a12a4f166","analytics","benchmarks","benchmarks/96e3f022-a79f-4cfd-a591-261ef568ffbe","forensics","forensics/b52fadfc-8236-49bc-890b-e199172b550b","investigator","investigator/b52fadfc-8236-49bc-890b-e199172b550b","status","project"]
paths.push('soc/alerts/'+(await api('soc/alerts'))[0].id)
if(process.argv[2])paths.push('endpoint','settings','reports')
for(const path of paths){
 await p.goto(base+path)
 await p.locator('h1').first().waitFor()
 await p.waitForLoadState('networkidle')
 const title=await p.locator('h1').first().innerText()
 const forms=await p.locator('main form').count()
 const controls=await p.locator('main button,main a,main label,main summary').allTextContents()
 const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
 console.log(title,controls.length,overflow)
 report.push({path,title,forms,controls,overflow})
 await p.screenshot({path:out+'/'+report.length+'.png'})
}
writeFileSync(out+'/inventory.json',JSON.stringify(report,null,2))
console.log(errors)
}finally{await browser.close()}
