import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
const output = new URL('../.run/',import.meta.url)
mkdirSync(output,{recursive:true})
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
  for(const width of [1366,375]){
    const page=await browser.newPage({viewport:{width,height:850}})
    const errors=[]
    let requests=0, offline=false
    page.on('console',m=>{if(!offline&&m.type()==='error')errors.push(m.text())})
    page.on('pageerror',e=>errors.push(e.message))
    page.on('requestfailed',r=>{if(!offline)errors.push(r.url())})
    page.on('response',r=>{
      if(r.status()>=400) errors.push(r.url())
      if(r.url().endsWith('/system/status')&&r.ok())requests++
    })
    const check=async title=>{
      await page.getByRole('heading',{name:title,exact:true}).waitFor()
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    }
    await page.goto('http://127.0.0.1:5173/')
    await check('Overview')
    await page.screenshot({path:fileURLToPath(new URL('after13/base-'+width+'.png',output)),fullPage:true})
    await page.getByText('Security event activity').waitFor()
    await page.getByText(/Ollama .*AgentShield/).first().waitFor()
    await page.getByLabel('Use dark theme').click()
    await page.reload()
    await page.getByLabel('Use light theme').waitFor()
    await page.getByText(/Ollama .*AgentShield/).first().waitFor()
    await page.locator('.health[data-ok=true]').waitFor()
    const before=requests
    if(width===375)await page.getByLabel('Open navigation').click()
    await page.getByRole('link',{name:'System status',exact:true}).click()
    await page.getByText('Ready',{exact:true}).waitFor()
    await check('System status')
    await page.getByText('Refresh').click()
    await page.getByText('Ready',{exact:true}).waitFor()
    assert.equal(requests-before,2)
    if(width===375)await page.getByLabel('Open navigation').click()
    await page.getByRole('link',{name:'Project information'}).click()
    await check('Project information')
    if(width===375)await page.getByLabel('Open navigation').click()
    await page.getByRole('link',{name:'Overview'}).click()
    await check('Overview')
    assert.deepEqual(errors,[])
    offline=true
    await page.route('**/api/v1/system/status',r=>r.abort())
    await page.locator('.health').click()
    await page.getByText(/Backend disconnected/).waitFor()
    await page.unroute('**/api/v1/system/status')
    await page.getByText('Refresh').click()
    await page.getByText('Ready',{exact:true}).waitFor()
    await page.goto('http://127.0.0.1:5173/settings')
    await page.getByRole('button',{name:'Light theme',exact:true}).click()
    await page.getByText('Expand all groups').click()
    await page.getByText('Collapse sidebar on desktop').click()
    await page.getByText('Expand sidebar on desktop').click()
    await page.locator('main a[href="/endpoint"]').click()
    await check('Endpoint Security')
    console.log(width,'passed including disconnect & recovery')
    await page.close()
  }
} finally {await browser.close()}
