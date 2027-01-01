// Run only against a disposable database. Each viewport archives one fictional trial.
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
import {mkdirSync} from 'node:fs'
const output=new URL('../.run/after12/',import.meta.url)
mkdirSync(output,{recursive:true})
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
  for(const width of [1366,375]){
    const page=await browser.newPage({viewport:{width,height:850}})
    page.setDefaultTimeout(7500)
    const errors=[]
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    page.on('pageerror',e=>errors.push(e.message))
    page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
    const button=name=>page.getByRole('button',{name,exact:true})
    const click=name=>button(name).click()
    const state=name=>page.locator('.between .tag').filter({hasText:name}).waitFor()
    const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    const confirm=async(name,allow=true)=>{
      const seen=page.waitForEvent('dialog')
      page.once('dialog',d=>allow?d.accept():d.dismiss())
      await click(name)
      await seen
    }
    try {
      await page.goto('http://127.0.0.1:5173/')
      if(width===375)await page.getByLabel('Open navigation').click()
      await page.getByRole('link',{name:'Simulation Lab',exact:true}).click()
      await click('New environment')
      await page.getByLabel('Name',{exact:true}).fill('Synthetic trial '+width)
      await page.getByLabel('Description').fill('Local browser verification')
      await fits()
      await click('Create environment')
      await state('CREATED')
      assert(await button('Start').isDisabled())
      await click('Initialize')
      await state('READY')
      await page.getByText(/SYN-0001/).first().click()
      await page.getByText(/Lumen Sample Works/).first().waitFor()
      await page.getByLabel('Classification').selectOption('RESTRICTED')
      await page.getByText(/SYN-0009/).waitFor()
      await fits()
      await page.screenshot({path:fileURLToPath(new URL('lab-'+width+'.png',output)),fullPage:true})
      await click('Start')
      await state('RUNNING')
      assert(await button('Reset').isDisabled())
      await click('Stop')
      await state('STOPPED')
      await click('Snapshots')
      await click('Create snapshot')
      await click('Verify integrity')
      await page.getByText(/Integrity verified/).waitFor()
      await fits()
      await confirm('Restore')
      await state('READY')
      await confirm('Reset',false)
      await confirm('Reset')
      await click('History')
      await page.getByText(/reset · SUCCESS/).waitFor()
      await page.getByText(/restore · SUCCESS/).waitFor()
      await confirm('Archive')
      await state('ARCHIVED')
      await page.getByText(/archive · SUCCESS/).waitFor()
      assert(await button('Start').isDisabled())
      await click('Use dark theme')
      await page.reload()
      await button('Use light theme').waitFor()
      await state('ARCHIVED')
      await fits()
      assert.deepEqual(errors,[])
      console.log(width,'Lab passed')
    }catch(e){console.log(errors,await page.locator('main').innerText());throw e}
    await page.close()
  }
}finally{await browser.close()}
