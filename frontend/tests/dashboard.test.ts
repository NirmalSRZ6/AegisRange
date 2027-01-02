// @vitest-environment node
import {afterEach,beforeEach,it,expect,vi} from 'vitest'
import {readFileSync} from 'node:fs'
import {demo as localMode} from '../src/provider'
import inventory from '../../demo/inventory.json'

const read=(name:string)=>readFileSync(new URL('../../demo/dashboard/'+name+'.json',import.meta.url),'utf8')
const fetchStudy=vi.fn(async(url:string)=>{
 const key=url.slice(6,-5)
 expect(url).toBe('/data/'+key+'.json')
 expect(Object.hasOwn(inventory,key)).toBe(true)
 return new Response(read(key))
})
beforeEach(()=>{vi.resetModules();fetchStudy.mockClear();vi.stubGlobal('fetch',fetchStudy)})
afterEach(()=>{vi.unstubAllGlobals()})
async function request(key:string,body?:object){
 const {transport}=await import('../src/demoProvider')
 return transport(key,body?{method:'POST',body:JSON.stringify(body)}:{})
}
async function get(key:string,body?:object){
 const r=await request(key,body)
 expect(r.ok,key).toBe(true)
 return r.json()
}
it('separates local transport and rejects privileged keys without forwarding them',async()=>{
 expect(localMode).toBe(false)
 expect((await import('../src/demoProvider')).demo).toBe(true)
 for(const target of ['agent/status','agent/runs','ml/training','protection/status','endpoint','benchmarks','investigator','../private']){
  expect((await request(target,{mode:'local'})).ok).toBe(false)
 }
 expect(fetchStudy).not.toHaveBeenCalled()
})
it('validates assets before reading any data',async()=>{
 fetchStudy.mockResolvedValueOnce(new Response('{}'))
 expect((await request('overview')).status).toBe(503)
 expect((await get('overview')).counts.events).toBe(601)
})
it('derives totals and distinguishes detection events from result windows',async()=>{
 const a=await get('overview')
 expect(a.counts).toEqual({events:601,alerts:28,incidents:15,active:0,verified:15})
 expect(a.severity).toEqual({medium:21,high:7})
 expect(fetchStudy).toHaveBeenCalledTimes(1)
 expect((await get('events/summary')).detections).toBe(84)
 const replay=await get('events/replay')
 expect(replay.length).toBe(601)
 expect(replay[0].cursor).toBe(1)
 expect((await get('soc/alerts?severity=high')).length).toBe(7)
})
it('limits notes and preserves the original dataset',async()=>{
 const id=(await get('soc/incidents'))[0].id
 const path='soc/incidents/'+id
 await get(path,{text:'Review',status:'INVESTIGATING'})
 await get(path,{text:'Reviewed',status:'RESOLVED'})
 expect((await get('overview')).counts.incidents).toBe(14)
 expect(JSON.parse(read('monitor')).incidents[0].status).toBe('OPEN')
 for(let i=0;i<18;i++)await get(path,{text:'x'})
 expect((await request(path,{text:'full'})).ok).toBe(false)
})
it('enforces lab bounds, transitions and real snapshot integrity',async()=>{
 expect((await request('simulations',{name:'X',seed:1,count:31})).ok).toBe(false)
 const config={name:'Sample',seed:1,count:10}
 const lab='simulations/'+(await get('simulations',config)).id+'/'
 expect((await request(lab+'start',{})).ok).toBe(false)
 for(const op of ['initialize','start','stop','snapshots'])await get(lab+op,{})
 const snap=lab+'snapshots/'+(await get(lab+'snapshots')).items[0].id
 expect((await get(snap+'/verify')).valid).toBe(true)
 expect((await get(snap+'/restore',{})).count).toBe(10)
 for(let i=0;i<4;i++)await get('simulations',config)
 expect((await request('simulations',config)).ok).toBe(false)
})
it('binds each investigation to the published records and detects changes',async()=>{
 for(const card of await get('evidence')){
  const path='evidence/'+card.id
  expect((await get(path+'/verify',{})).status).toBe('VERIFIED')
  expect((await get(path+'/verify?alter=1',{})).status).toBe('MISMATCH')
  const view=await get(path+'/view',{})
  for(const m of await get('investigator?collection='+card.id))for(const c of m.answer?.claims??[]){
   expect(view.items.find((i:{id:string})=>i.id===c.id).record).toEqual(c.record)
  }
 }
})
it('retains recorded outcomes, synthetic endpoint fixtures and compatible comparisons',async()=>{
 expect(await get('scenarios')).toHaveLength(25)
 expect(await get('agent/library')).toHaveLength(10)
 expect((await get('protection/decisions?decision=DENY'))[0].source).toBe('AgentShield')
 expect((await get('endpoint')).rows).toHaveLength(7)
 expect((await get('research')).suites).toHaveLength(10)
 expect((await get('ml/evaluations'))[0].report.results.rules.f1).toBeCloseTo(0.7143)
})
