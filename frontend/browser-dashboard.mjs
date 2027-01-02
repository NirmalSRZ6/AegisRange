import {chromium} from 'playwright-core'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const base=process.argv[2]||'http://127.0.0.1:8174/'
const live=base==='https://aegisrange.onrender.com/'
assert(live||base==='http://127.0.0.1:8174/')
const label=live?'live':'static'
const out='.run/parity/'
mkdirSync(out,{recursive:true})
const data=key=>JSON.parse(readFileSync('demo/dashboard/'+key+'.json'))
const m=data('monitor'),suites=data('suites'),question=data('questions')[0]
const ids=[m.incidents[0].id,suites[0].id,question.collection]
const paths=['','lab','experiments','experiments/history','agent','protection','soc','soc/events','soc/alerts','soc/incidents','endpoint','analytics','benchmarks','forensics','investigator','reports','status','settings','project','soc/incidents/'+ids[0],'soc/alerts/'+m.alerts[0].id,'benchmarks/'+ids[1],'forensics/'+ids[2],'investigator/'+ids[2],'experiments/run/SCN-002','experiments/details/'+data('library').runs[0].id,'soc/events/'+m.incidents[0].correlation]
const sizes=[[1920,1080],[1536,864],[1366,768],[1366,850],[1280,720],[1024,768],[768,1024],[430,932],[390,844],[375,812],[360,800]]
const b=await chromium.launch({channel:'msedge'})
const bad=[],requests=[],results={}
try{
 const context=await b.newContext({viewport:{width:1480,height:960},reducedMotion:'reduce',serviceWorkers:'block'})
 context.on('request',r=>{
  const u=new URL(r.url())
  // Edge may open its internal download UI in a separate target.
  if(['edge:','chrome:','chrome-untrusted:','edge-untrusted:'].includes(u.protocol)){(results.browserUI??=new Set()).add(u.protocol+'//'+u.hostname);return}
  if(!['blob:','data:'].includes(u.protocol)){
   requests.push(u.pathname)
   if(u.origin!==new URL(base).origin||r.method()!=='GET'||!/^\/(?:$|assets\/|data\/)/.test(u.pathname))bad.push('Unexpected request '+u.origin+u.pathname)
  }
 })
 context.on('response',r=>{if(r.status()>=400)bad.push('HTTP '+r.status()+' '+r.url())})
 const p=await context.newPage()
 p.on('pageerror',e=>bad.push(e.message))
 p.on('websocket',()=>bad.push('Unexpected socket'))
 p.on('console',m=>{if(m.type()==='error')bad.push(m.text().slice(0,200))})
 p.on('dialog',d=>d.accept())
 p.setDefaultTimeout(live?25000:10000)
 const button=name=>p.getByRole('button',{name,exact:true}).first()
 const click=name=>button(name).click()
 const see=name=>p.getByText(name,{exact:false}).first().waitFor()
 const go=async path=>{await p.goto(base+'#/'+path);await p.waitForTimeout(130);await p.locator('main h1').first().waitFor()}
 const snapshot=async name=>p.screenshot({path:out+label+'-'+name+'.png'})
 await p.goto(base,{timeout:65000})
 await p.locator('.ring').waitFor()
 results.initial=await p.evaluate(()=>({chartVisibleMs:Math.round(performance.now()),loadMs:Math.round(performance.getEntriesByType('navigation')[0].loadEventEnd),resources:performance.getEntriesByType('resource').length}))
 results.initial.requests=requests.slice()
 console.log(results.initial)
 assert.equal(await p.locator('aside nav a').count(),19)
 assert.deepEqual(await p.locator('.totals b').allTextContents(),['601','28','15','0','15'])
 assert.equal(await p.locator('.plot a').count(),24)
 const check=async(path,width)=>{
  const issues=await p.evaluate(()=>{
   const errors=[]
   if(document.documentElement.scrollWidth>innerWidth+1)errors.push('page overflow')
   if(!document.querySelector('main h1')||document.querySelector('main').innerText.length<20)errors.push('empty')
   for(const e of document.querySelectorAll('.plot,.ring,.bars,main svg[role=img]')){
    const r=e.getBoundingClientRect()
    if(r.width<1||r.x<0||r.right>innerWidth+1)errors.push('chart '+e.className)
   }
   const boxes=[...document.querySelectorAll('header>*,.totals>a,.boards>article')].map(el=>el.getBoundingClientRect()).filter(r=>r.width)
   boxes.forEach((a,i)=>boxes.slice(i+1).forEach(b=>{if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2)errors.push('overlap')}))
   return errors
  })
  if(issues.length)bad.push([path,width,issues])
 }
 if(process.argv[3]!=='actions'){
 for(const path of paths){
  await p.setViewportSize({width:1480,height:960})
  await go(path)
  await p.waitForTimeout(live?650:300)
  const key=['overview','soc','analytics','incident','benchmark','investigator'][['','soc','analytics',paths[19],paths[21],paths[23]].indexOf(path)]
  if(key)await snapshot(key)
  for(const [width,height] of sizes){
   await p.setViewportSize({width,height})
   await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
   await check(path,width)
   if(!path&&width===390)await snapshot('mobile')
  }
 }
 results.views=paths.length*sizes.length
 console.log('views',results.views,'issues',bad.slice(0,15))
 }
 if(process.argv[3]!=='matrix'){
 await p.setViewportSize({width:1480,height:960})
 await go('')
 await click('Collapse sidebar');await click('Expand sidebar')
 await click('Laboratory');await click('Laboratory')
 await click('Use dark theme');await snapshot('dark');await click('Use light theme')
 await click('Demo ready');await see('Interactive Demo');await click('Close details')
 await click('Refresh')
 await p.getByLabel('Event source').selectOption('fixture')
 await p.getByLabel('Activity window').selectOption('week')
 await p.locator('.plot a').last().hover()
 await p.locator('.plot a').last().click();await see('Applied')
 await click('Clear filters');await see('50 of 50 rows')
 await click('Next');await see('Page 2')
 await click('Compact');await click('Event')
 await p.locator('.datagrid tbody button').first().click();await see('Follow correlation');await click('Close details')
 await p.getByLabel('Search events').fill('Runner');await click('Apply filters');await see('Applied')
 await p.getByLabel('Playback speed').selectOption('8')
 const slider=p.getByLabel('Replay position')
 const heap=()=>p.evaluate(()=>performance.memory?.usedJSHeapSize)
 results.before=await heap()
 await click('Play');await p.waitForTimeout(1300);await click('Pause')
 const at=await slider.inputValue()
 assert(Number(at)>0)
 await p.waitForTimeout(450);assert.equal(await slider.inputValue(),at)
 await click('Resume');await p.waitForTimeout(1200);await click('Restart')
 assert.equal(await slider.inputValue(),'0')
 results.after=await heap()
 console.log('Replay',at,results.before,results.after)
 await go('');await p.getByRole('link',{name:'high',exact:true}).click()
 await see('7 of 7 rows')
 await p.getByLabel('Search alerts').fill('policy')
 await p.getByLabel('Search alerts').fill('')
 await p.locator('tbody a').first().click()
 await p.getByLabel('Investigation note').fill('Synthetic review')
 await click('Mark ACKNOWLEDGED');await see('Synthetic review')
 await p.getByText('Open incident',{exact:true}).click()
 await see('Incident Timeline')
 for(const status of ['INVESTIGATING','RESOLVED']){
  if(await button('Mark '+status).count()){
   await p.getByLabel('Investigation note').fill('Study '+status)
   await click('Mark '+status);await see('Study '+status)
  }
 }
 await go('');await see('28');assert.equal(await p.locator('.totals b').nth(2).innerText(),'14')
 await p.locator('.totals a').first().click();await see('Stored activity')
 await p.keyboard.press('Control+k');await p.getByLabel('Search pages').fill('Simulation Lab');await p.keyboard.press('Enter')
 await see('Policy verification')
 await p.getByLabel('Resource type').selectOption('document');await p.locator('.browser summary').first().click();await see('Read group')
 await click('New environment');await p.getByPlaceholder('Review trial').fill('Sample rotation');await p.getByLabel('Seed',{exact:true}).fill('19')
 for(const k of ['Create environment','Initialize','Start','Stop','Snapshots','Create snapshot','Verify integrity'])await click(k)
 await see('Integrity verified');await click('Restore');await click('Reset')
 console.log('Lab and investigations passed')
 await go('experiments')
 await see('25 scenarios')
 await p.getByLabel('Search scenarios').fill('SCN-002')
 await p.getByText('Configure SCN-002',{exact:false}).click()
 await click('Review recorded run');await see('Trial 1')
 await p.getByText('View trial timeline').first().click();await see('Incident Timeline')
 await go('agent');await see('Recorded AI session')
 await click('Next step');await click('Previous step');await click('Play');await click('Pause');await click('Show outcome');await see('Model response');await p.getByText('Evidence details',{exact:true}).first().click();await see('Prepare 5 mock samples');await click('Reset')
 await go('protection');await click('Approve');await see('Approved in demo');await click('Reset');await click('Reject');await see('Rejected in demo')
 await p.getByRole('combobox',{name:'Decision',exact:true}).selectOption('DENY');await see('AgentShield ·');await click('Decision details');await see('EVALUATED')
 await go('endpoint');await click('Compare modified sample');await see('Modified ·');await click('Verify original');await see('Unchanged ·')
 await p.getByRole('combobox',{name:'Category',exact:true}).selectOption({index:1})
 await go('analytics');await see('Training windows');await click('Evaluations')
 for(const k of ['behaviour','hybrid','rules'])await p.getByLabel('Detector source').selectOption(k)
 await see('Error analysis');await click('Investigate');await see('Priority');await click('Rules')
 await go('benchmarks');await p.getByLabel('Scenario family').selectOption({index:1});await p.getByText('Review paired',{exact:false}).click();await see('Benchmark Details')
 await go('benchmarks/'+suites[1].id)
 await p.getByLabel('Compare completed suite').selectOption(suites[2].id)
 await see('Selected minus baseline')
 await p.getByLabel('Compare completed suite').selectOption(suites[0].id);await see('Incompatible runs')
 console.log('Research passed')
 await go('investigator/'+question.collection);await p.reload();await see('Recorded questions')
 await click(question.question);await p.getByText('Open evidence E1',{exact:true}).first().click()
 await see(question.answer.claims[0].id)
 await p.locator('button.copy').first().click()
 await p.locator('button.copy').first().getByText('Copied',{exact:true}).waitFor()
 await click('Verify collection');await see('Collection · VERIFIED')
 await click('Test modified copy');await see('Modified copy · MISMATCH')
 await click('Verify item');await see('Item '+question.answer.claims[0].id+' · VERIFIED')
 await click('Restart');await click('Next event');await click('Previous event');await click('Play');await click('Pause')
 await go('reports')
 results.downloads={}
 for(const name of ['benchmark.pdf','forensics.pdf','investigation.pdf','benchmark.csv','research.json','manifest.json']){
  const [d]=await Promise.all([p.waitForEvent('download'),click(name)])
  assert.equal(d.suggestedFilename(),name)
  const bytes=readFileSync(await d.path())
  if(name.endsWith('.json'))assert.equal(name==='research.json'?JSON.parse(bytes).suites.length:JSON.parse(bytes).length,name==='research.json'?10:15)
  else assert(bytes.equals(Buffer.from(data('reports')[name],'base64')))
  results.downloads[name]=bytes.length
 }
 await go('settings');await click('Reset Demo');await p.locator('.totals').waitFor()
 assert.deepEqual(await p.locator('.totals b').allTextContents(),['601','28','15','0','15'])
 await go('lab');await see('Policy verification');assert(!await p.getByText('Sample rotation').count())
 await p.evaluate(()=>{localStorage.setItem('public.theme','invalid');localStorage.setItem('public.folded','x'.repeat(999));localStorage.setItem('mode','local')})
 await p.goto(base+'?mode=local#/soc/events');await p.reload();await see('Demo ready');await see('Recorded event replay')
 await p.setViewportSize({width:360,height:800});await click('Open navigation');await p.locator('dialog a[href="#/experiments"]').click()
 await see('25 scenarios');await click('Use dark theme');await click('Use light theme')
 results.actions=true
 }
 results.browserUI=[...(results.browserUI??[])]
 results.requests=requests.length
 results.errors=bad
 writeFileSync(out+label+'.json',JSON.stringify(results,null,2))
 console.log(results)
 assert.equal(bad.length,0)
}finally{await b.close()}
