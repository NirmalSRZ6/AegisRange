import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
const browser=await chromium.launch({channel:'msedge',headless:true})
try {
 const base=process.argv[2]||'http://127.0.0.1:8173/'
 const live=base.startsWith('https:')
 assert(/^https:\/\/aegisrange[a-z0-9-]*\.onrender\.com\/$/.test(base)||/^http:\/\/127\.0\.0\.1:81[0-9]{2}\/$/.test(base))
 const p=await browser.newPage({reducedMotion:'reduce'})
 const errors=[]
 p.setDefaultTimeout(8000)
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 p.on('request',r=>{if(!r.url().startsWith(base)||r.method()!=='GET')errors.push('Unexpected request')})
 const click=name=>p.getByRole('button',{name,exact:true}).click()
 await p.goto(base)
 await p.getByText('Recorded AI review').waitFor()
 const sizes=[[1920,1080],[1536,864],[1366,768],[1280,720],[1024,768],[768,1024],[430,932],[390,844],[375,812],[360,800]]
 for(const name of ['Case explorer','Research results','Integrity']){
   await click(name)
   await p.reload()
   await p.getByRole('button',{name,pressed:true,exact:true}).waitFor()
   if(name==='Research results'){
     await click('Missed detections')
     await p.getByRole('img',{name:'Behaviour forest 33'}).waitFor()
   }
   for(const [width,height] of sizes){
     await p.setViewportSize({width,height})
     await p.emulateMedia({colorScheme:width<600?'dark':'light'})
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
     if(name==='Case explorer'&&[1536,375].includes(width))await p.screenshot({path:'.run/check14/'+(live?'remote':'local')+'-'+width+'.png',fullPage:true})
   }
 }
 const [download]=await Promise.all([p.waitForEvent('download'),p.getByText('Download synthetic report (JSON)').click()])
 assert.equal(createHash('sha256').update(readFileSync(await download.path())).digest('hex'),await p.locator('code').innerText())
 await click('Case explorer')
 const old=await p.locator('html').getAttribute('data-theme')
 await p.getByRole('button',{name:/theme/}).click()
 assert.notEqual(old,await p.locator('html').getAttribute('data-theme'))
 await p.getByRole('button',{name:/Alert · 2/}).click()
 await p.getByText(/Alert details/).waitFor()
 await p.getByText('Public brief',{exact:false}).first().click()
 await p.getByRole('button',{name:/Alert · 0/}).click()
 await p.getByText(/No matching events/).waitFor()
 await p.getByLabel('Find a scenario').fill('absent')
 await p.getByText(/No results/).waitFor()
 await p.getByLabel('Find a scenario').fill('Busy')
 await p.getByText(/Busy reader/).click()
 await click('Play')
 await p.getByText(/details · 2/).waitFor()
 await click('Pause')
 await click('Reset demo')
 assert.equal(await p.getByLabel('Find a scenario').inputValue(),'')
 await click('Next')
 await click('View operation 80')
 await p.getByText(/Operation details · 1/).waitFor()
 if(!process.argv[2])for(const path of ['api/v1/agent/status','api/v1/evidence','docs','openapi.json','viewer.py','.env','x','api/v1/endpoint']){
   assert.equal((await p.request.get(base+path)).status(),404)
   assert.equal((await p.request.post(base+path)).status(),405)
 }
 assert.equal(await p.locator('a.source').getAttribute('href'),'https://github.com/NirmalSRZ6/AegisRange')
 assert(await p.evaluate(()=>[...document.images].every(x=>x.naturalWidth>0)))
 await p.route('**/sample.json',async route=>route.fulfill({body:'{}'}))
 await p.reload()
 await p.getByRole('alert').waitFor()
 assert.deepEqual(errors,[])
 console.log('30 demo layouts, recorded playback, digest, download, reset, filtering, themes, deep links and damaged recording passed')
}finally{await browser.close()}
