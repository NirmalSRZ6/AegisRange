import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
const page=await browser.newPage({viewport:{width:1366,height:868}})
const sockets=[]
await page.routeWebSocket('**/events/live*',route=>{
  sockets.push(route)
  route.connectToServer()
})
await page.goto('http://127.0.0.1:5173/soc/events')
await page.getByText('Connected',{exact:true}).waitFor()
const first=sockets.at(-1)
await first.close({code:1001})
await page.getByText(/Polling · reconnecting/).waitFor()
await page.getByText('Connected',{exact:true}).waitFor()
const second=sockets.at(-1)
assert.notEqual(second,first)
const cursor=new URL(second.url()).searchParams.get('after')
assert(Number(cursor)>0)
console.log('Reconnected from',cursor)
await page.goto('http://127.0.0.1:5173/analytics')
await page.getByText('Investigate',{exact:true}).click()
await page.getByText('Feature values and training context').first().click()
await page.screenshot({path:'.run/after13/investigation.png',fullPage:false})
await page.getByText('Related events').first().click()
await page.getByText('Incident Timeline').waitFor()
await page.getByText(/Inspect #/).first().waitFor()
console.log('Investigation to timeline passed')
}finally{await browser.close()}
