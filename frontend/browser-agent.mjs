// Use a disposable native database with a running 30-record seed 2028 environment.
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
  for(const width of [1366,375]){
    const page=await browser.newPage({viewport:{width,height:850}})
    page.setDefaultTimeout(45000)
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
    const shot=async name=>{
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      await page.screenshot({path:fileURLToPath(new URL('../.run/after13/agent-'+width+'-'+name+'.png',import.meta.url)),fullPage:true})
    }
    const click=name=>page.getByRole('button',{name,exact:true}).click()
    const state=label=>page.locator('article[aria-label=Execution] .tag',{hasText:label}).waitFor()
    await page.goto('http://127.0.0.1:5173/')
    if(width===375)await page.getByLabel('Open navigation').click()
    await page.getByRole('link',{name:'Agent Workspace'}).click()
    await page.getByText('Live inference available').waitFor()
    await page.getByLabel('Active environment').selectOption({index:0})
    await page.getByText(/Seed 2028/).waitFor()
    if(width===1366){
      await click('Compare')
      await click('Execute')
      await state('COMPLETED')
      await page.getByText('Model response').waitFor()
      assert.equal(await page.locator('.agent .entry').count(),2)
      console.log('Live comparison',await page.locator('.answer').innerText())
      await shot('comparison')
      await click('Draft')
      await click('Execute')
      await page.getByRole('dialog').waitFor()
      await shot('review')
      await click('Reject')
      await state('CANCELLED')
      await page.getByText('Draft rejected',{exact:true}).waitFor()
      await click('Budget')
      await click('Execute')
      await click('Cancel')
      await page.getByText('Cancelled locally',{exact:true}).waitFor()
    }
    await click('Use dark theme')
    await page.getByLabel('Status filter').selectOption('COMPLETED')
    await page.locator('.history button.choice').filter({hasText:'compare their sample quantities'}).first().click()
    await page.getByText('Model response').waitFor()
    await shot('history')
    assert.deepEqual(errors,[])
    // Controlled transport interruption, never used for screenshots or inference evidence.
    await page.route('**/agent/status',r=>r.fulfill({json:{service:'offline',model:'qwen3-vl:4b-instruct',checked_at:new Date().toISOString(),available:false,ready:false}}))
    await click('Refresh')
    await page.getByText(/Ollama offline/).waitFor()
    assert(await page.getByRole('button',{name:'Execute'}).isDisabled())
    await page.unroute('**/agent/status')
    await click('Refresh')
    await page.getByText('Live inference available').waitFor()
    await page.route('**/agent/runs/*',r=>r.abort(),{times:1})
    await click('Refresh')
    await page.getByText(/Run connection interrupted/).waitFor()
    await page.getByText(/Run connection interrupted/).waitFor({state:'hidden'})
    assert.deepEqual(errors.filter(e=>!e.includes('ERR_FAILED')),[])
    console.log(width,'Agent Workspace passed, controlled network errors',errors)
    await page.close()
  }
}finally{await browser.close()}
