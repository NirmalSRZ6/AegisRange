// Run after browser-audit.mjs after13 on the same disposable copy.
import {chromium} from 'playwright-core'
import {readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'

const routes=JSON.parse(readFileSync('.run/after13/inventory.json'))
const browser=await chromium.launch({channel:'msedge',headless:true})
const results=[],errors=[]
try {
 const page=await browser.newPage({reducedMotion:'reduce'})
 page.setDefaultTimeout(9000)
 page.on('pageerror',e=>errors.push(e.message))
 const selectors='main [role=alert],main [role=status],main .error'
 for(const {path,title} of routes){
  const url=new URL(path,'http://127.0.0.1:5173/')
  assert.equal(url.origin,'http://127.0.0.1:5173')
  const calls=new Set()
  const match='**/api/v1/**'
  let release
  const gate=new Promise(r=>release=r)
  await page.route(match,async r=>{
    calls.add(r.request().method()+' '+new URL(r.request().url()).pathname)
    await gate
    await r.abort()
  })
  await page.goto(url.href)
  const heading=page.locator('main h1').first()
  await heading.waitFor()
  await page.waitForTimeout(520)
  const pending=await page.locator(selectors).count()
  release()
  await page.waitForTimeout(550)
  const alerts=await page.locator(selectors).allTextContents()
  const failure=/unavailable|disconnect|failed|error|cannot|could not|offline|retry|unable|connection|reach|request|load .*again/i.test(await page.locator('main').innerText())
  await page.unroute(match)
  await page.reload()
  await heading.waitFor()
  assert.equal(await heading.innerText(),title)
  await page.waitForLoadState('networkidle')
  await page.getByLabel('Use dark theme').click()
  await page.getByLabel('Use light theme').click()
  await page.keyboard.press('Control+k')
  await page.getByLabel('Search pages').waitFor()
  await page.keyboard.press('Escape')
  await page.getByLabel('Search pages').waitFor({state:'hidden'})
  results.push({path,calls:[...calls],pending,failure,alerts})
  if(calls.size&&!failure)console.log('Inspect failure signal',path,alerts)
 }
 writeFileSync('.run/after13/states.json',JSON.stringify(results,null,2))
 console.log('Routes, API, text signal, exceptions',results.length,results.filter(r=>r.calls.length).length,results.filter(r=>r.failure).length,errors)
 assert(results.every(row=>!row.calls.length||(row.pending&&row.failure)))
 assert.deepEqual(errors,[])
}finally{await browser.close()}
