// Seal reviewed projections with browser-compatible SHA-256 over compact UTF-8 JSON.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,mkdirSync,lstatSync} from 'node:fs'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
import {dirname,resolve} from 'node:path'

const dir=dirname(fileURLToPath(import.meta.url))
const sha=value=>createHash('sha256').update(value).digest('hex')
export const keys='monitor library lab sessions endpoint suites analytics collections questions reports'.split(' ')
export function validate(data){
 const {monitor:m,library:l,collections,questions,sessions,endpoint,lab,suites,analytics,reports}=data
 function ids(list,k='id'){
  const set=new Set(list.map(x=>x[k]))
  assert(list.length&&set.size===list.length&&!set.has(undefined))
  return set
 }
 const scenarios=ids(l.scenarios),runs=ids(l.runs),events=ids(m.events,'cursor'),agents=ids(sessions.agents),incidents=ids(m.incidents),alerts=ids(m.alerts)
 assert.equal(scenarios.size,25)
 assert.equal(lab.resources.length,30)
 for(const r of l.runs)assert(scenarios.has(r.config.scenario)&&r.trials.length)
 for(const e of m.events){
  assert(!isNaN(Date.parse(e.occurred))&&e.source&&e.action&&e.extra)
  if(e.experiment)assert(runs.has(e.experiment))
  if(e.agent)assert(agents.has(e.agent))
  if(e.category==='alert')assert(alerts.has(e.extra.ref))
  if(e.category==='incident')assert(incidents.has(e.extra.ref))
 }
 for(const a of m.alerts)assert(incidents.has(a.incident)&&a.evidence.length&&a.evidence.every(i=>events.has(i)))
 for(const c of collections){
  assert(runs.has(c.experiment)&&(!c.incident||incidents.has(c.incident))&&c.items.length)
  const linked=ids(c.items)
  for(const item of c.items){
   const {digest,bytes,...body}=item
   assert.equal(digest,sha(JSON.stringify(body)))
   assert.equal(bytes,Buffer.byteLength(JSON.stringify(body)))
  }
  assert.equal(c.checksum,sha(JSON.stringify(c.items.map(i=>i.digest))))
  for(const q of questions.filter(q=>q.collection===c.id))for(const claim of q.answer?.claims||[])assert(linked.has(claim.id))
 }
 assert(questions.every(q=>collections.some(c=>c.id===q.collection)))
 for(const d of sessions.decisions)assert(agents.has(d.run_id))
 for(const s of suites)for(const t of s.trials)assert(runs.has(t.experiment))
 assert.equal(analytics.results.length,m.detections)
 assert.equal(endpoint.rows.length,7)
 assert(Object.values(endpoint.health).every(x=>x==='FIXTURE'))
 for(const k of ['benchmark','forensics','investigation']){
  const pdf=Buffer.from(reports[k+'.pdf'],'base64')
  assert(pdf.toString('ascii',0,5)==='%PDF-'&&pdf.includes('%%EOF'))
 }
 assert.equal(Buffer.from(reports['benchmark.csv'],'base64').toString().trim().split('\n').length,1+suites.flatMap(s=>s.trials).length)
}
export function read(dir){
 return Object.fromEntries(keys.map(key=>{
  const file=resolve(dir,key+'.json')
  assert(lstatSync(file).isFile())
  const raw=readFileSync(file,'utf8')
  assert(!/localhost|127\.0\.0\.1|[A-Z]:\\|@|https?:\/\/|\.sqlite|bearer |private.key|password|credential|api.key/i.test(raw),key)
  return [key,JSON.parse(raw)]
 }))
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const data=read(resolve(dir,'../.run/parity/stage'))
 for(const card of data.collections){
  for(const item of card.items){
   const body=JSON.stringify(item)
   Object.assign(item,{digest:sha(body),bytes:Buffer.byteLength(body)})
  }
  card.checksum=sha(JSON.stringify(card.items.map(i=>i.digest)))
 }
 validate(data)
 mkdirSync(resolve(dir,'dashboard'),{recursive:true})
 const inventory={}
 for(const k of keys){
  const raw=JSON.stringify(data[k])+'\n'
  inventory[k]=sha(raw)
  writeFileSync(resolve(dir,'dashboard',k+'.json'),raw)
 }
 writeFileSync(resolve(dir,'inventory.json'),JSON.stringify(inventory,null,2)+'\n')
}
