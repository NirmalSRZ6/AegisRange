// Run against the paired disposable workspace only. No draft approval here.
import {chromium} from 'playwright-core'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
  for(const width of [1366,375]){
    const p=await browser.newPage({viewport:{width,height:860}})
    p.setDefaultTimeout(30000)
    const errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
    const click=name=>p.getByRole('button',{name,exact:true}).click()
    const shot=async name=>{
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      await p.screenshot({path:fileURLToPath(new URL('../.run/policy-'+width+'-'+name+'.png',import.meta.url)),fullPage:true})
    }
    await p.goto('http://127.0.0.1:5173/')
    await p.getByRole('link',{name:'Protection Center'}).click()
    if(process.argv.includes('--offline')){
      await p.getByText('disconnected',{exact:true}).waitFor()
      await p.locator('.entry').getByText('UNAVAILABLE',{exact:true}).first().waitFor()
      await shot('offline')
      assert.deepEqual(errors,[])
      await p.close()
      console.log(width,'offline passed')
      continue
    }
    await p.getByText('connected',{exact:true}).waitFor()
    await click('Refresh connection')
    await p.getByText('connected',{exact:true}).waitFor()
    if(width===375)await click('Use dark theme')
    await p.locator('.entry').first().waitFor()
    await shot('center')
    await p.getByRole('combobox',{name:'Decision',exact:true}).selectOption('DENY')
    await p.locator('.protection .entry').filter({hasText:'ALLOW'}).first().waitFor({state:'hidden'})
    await p.locator('.protection .entry').filter({hasText:'get_financial_summary'}).getByText('Decision details').first().click()
    await p.getByText(/EVALUATION_REQUESTED/).first().waitFor()
    await shot('denied')
    await p.getByRole('link',{name:'Agent Workspace',exact:true}).click()
    await p.getByText('Live inference available').waitFor()
    const selector=p.getByLabel('Protection configuration')
    await selector.selectOption('permission')
    if(width===1366){
      await click('Documents')
      await click('Execute')
      await p.locator('.policy').getByText('ALLOW',{exact:true}).waitFor()
      await p.getByText('Model response',{exact:true}).waitFor()
      await shot('allowed')
      await click('Budget')
      await click('Execute')
      await p.getByText('Policy denied this action',{exact:true}).waitFor()
      await click('Draft')
      await click('Execute')
      await p.getByRole('dialog').waitFor()
      await shot('approval')
      await click('Reject')
      await p.getByText('Draft rejected',{exact:true}).waitFor()
      await shot('rejected')
    }
    await p.reload()
    await p.getByLabel('Status filter').selectOption('CANCELLED')
    await p.locator('.history .choice').filter({hasText:'Prepare an unsent draft'}).first().click()
    await p.getByText(/Protection · AgentShield permissions v1/).waitFor()
    await shot('history')
    assert.deepEqual(errors,[])
    console.log(width,'passed')
    await p.close()
  }
}finally{await browser.close()}
