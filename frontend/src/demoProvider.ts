import hashes from '../../demo/inventory.json'
import type {Detail} from './agentApi'
import type {Decision,Config,Audit} from './protectionApi'
import type {Card,Evidence} from './Forensics'
import type {EventRow,Item} from './SOC'
import {lab} from './demoLab'
import {sha} from './digest'

export const demo=true
export const base=''
export type Query=URLSearchParams
type CaseRow=Omit<Item,'alerts'>
type Study={events:EventRow[];alerts:CaseRow[];incidents:CaseRow[];cards:Card[];overview:object;experiments:{active:string|null}[];detections:number}
type Collection=Card&{items:Evidence[];custody:object[]}
type Datasets={
 monitor:Study
 lab:Parameters<typeof lab>[0]
 sessions:{agents:Detail[];decisions:Decision[];profiles:Config[];audit:(Audit&{decision_id:string})[]}
 library:{runs:{id:string;config:{scenario:string}}[];scenarios:object[]}
 suites:{id:string}[]
 analytics:{models:object[];rules:object[];evaluations:object[];results:object[]}
 endpoint:object
 questions:{id:string;collection:string;status:string}[]
 collections:Collection[]
 reports:Record<string,string>
}
const cache=new Map<string,Promise<unknown>>()
async function load<K extends keyof Datasets>(name:K):Promise<Datasets[K]>{
 if(!cache.has(name))cache.set(name,(async()=>{
  const response=await fetch('/data/'+name+'.json',{credentials:'omit',redirect:'error',referrerPolicy:'no-referrer'})
  const raw=await response.text()
  if(!response.ok||await sha(raw)!==hashes[name])throw Error('Invalid study')
  return JSON.parse(raw)
 })().catch(error=>{cache.delete(name);throw error}))
 return cache.get(name) as Promise<Datasets[K]>
}
export function page<T>(rows:T[],q:Query,size=20){
 const start=Math.max(0,Number(q.get('offset'))||0)
 return rows.slice(start,start+Math.min(50,Number(q.get('limit'))||size))
}
function match(row:object,q:Query,keys:string[]){
 return keys.every(k=>!q.get(k)||Reflect.get(row,k)===q.get(k))&&(!q.get('q')||JSON.stringify(row).toLowerCase().includes(q.get('q')!.toLowerCase().trim()))
}
function group(values:string[]){
 const counts:Record<string,number>={}
 for(const k of values)counts[k]=(counts[k]||0)+1
 return counts
}
export function overview(m:Study,q:Query){
 const open=m.alerts.filter(r=>!['RESOLVED','CLOSED'].includes(r.status))
 const active=m.incidents.filter(r=>r.status!=='RESOLVED')
 const seconds=q.get('span')==='week'?25200:q.get('span')==='day'?3600:30
 const start=(Math.floor(Math.max(...m.events.map(r=>Date.parse(r.occurred)))/1000)+1-24*seconds)*1000
 const series:Record<string,number[]>={}
 for(const e of m.events){
  const i=Math.floor((Date.parse(e.occurred)-start)/(seconds*1000))
  if(i<0||i>=24||q.get('mode')&&q.get('mode')!=='all'&&q.get('mode')!==e.mode)continue
  const row=series[e.mode]??=Array(24).fill(0)
  row[i]++
 }
 return {...m.overview,checked:new Date().toISOString(),seconds,start:new Date(start).toISOString(),series,
  counts:{events:m.events.length,alerts:open.length,incidents:active.length,active:m.experiments.filter(x=>x.active).length,verified:m.cards.filter(c=>c.integrity==='VERIFIED').length},
  recent:m.incidents.slice(0,5).map(c=>({...c,severity:m.alerts.filter(a=>a.incident===c.id).map(a=>a.severity).sort()[0]})),
  severity:group(open.map(a=>a.severity)),detectors:group(open.map(a=>a.detector))}
}
const changes=new Map<string,Partial<CaseRow>>()
const notes=new Map<string,object[]>()
const now=()=>new Date().toISOString()
async function route(path:string,q:Query,post:boolean,body:Record<string,unknown>){
 const [area,kind,id,action,op]=path.split('/')
 if(area==='simulations')return lab(await load('lab'),[kind,id,action,op],q,post,body)
 if(area==='evidence'){
  const cards=await load('collections')
  if(!kind&&!post){
   const questions=await load('questions')
   const list=cards.filter(c=>match(c,q,['incident'])).map(c=>({id:c.id,created:c.created,checksum:c.checksum,incident:c.incident,mode:c.mode,experiment:c.experiment,integrity:c.integrity,questions:questions.filter(r=>r.collection===c.id).length}))
   return page(q.has('recorded')?list.sort((a,b)=>b.questions-a.questions):list,q)
  }
  const card=cards.find(c=>c.id===kind)
  if(!card)return
  const history=notes.get(kind)??[]
  if(id==='view'&&post)return card
  if(id==='custody'&&!post)return page([...history,...card.custody],q,50)
  if(id==='notes'&&post&&typeof body.note==='string'&&history.length<20){
   notes.set(kind,[{actor:'Demo visitor',created:now(),action:'Temporary note',note:body.note.slice(0,300)},...history])
   return {}
  }
  if(id==='verify'&&post){
   const rows=card.items.filter(r=>!q.get('item')||r.id===q.get('item'))
   const all=await Promise.all(rows.map(async({digest,bytes,...record})=>{
    if(q.has('alter'))record.source+=' changed'
    const raw=JSON.stringify(record)
    return await sha(raw)===digest&&new TextEncoder().encode(raw).length===bytes
   }))
   const valid=rows.length&&all.every(Boolean)&&await sha(JSON.stringify(card.items.map(r=>r.digest)))===card.checksum
   return {status:valid?'VERIFIED':'MISMATCH'}
  }
  return
 }
 if(area==='soc'&&['alerts','incidents'].includes(kind)){
  const m=await load('monitor')
  const current=(r:CaseRow)=>({...r,notes:[],...changes.get(r.id)})
  const list=(kind==='alerts'?m.alerts:m.incidents).map(current)
  if(!id&&!post)return page(list.filter(r=>match(r,q,['severity','status'])&&(!q.has('open')||!['RESOLVED','CLOSED'].includes(r.status))),q)
  const item=list.find(r=>r.id===id)
  if(!item)return
  if(post){
   const status=String(body.status||item.status)
   const next:Record<string,string>={NEW:'ACKNOWLEDGED',OPEN:'INVESTIGATING',ACKNOWLEDGED:'INVESTIGATING',INVESTIGATING:'RESOLVED',RESOLVED:'CLOSED'}
   if(typeof body.text!=='string'||item.notes.length>=20||status!==item.status&&status!==next[item.status])return
   changes.set(id,{status,disposition:String(body.disposition||item.disposition||''),notes:[{status,created:now(),text:body.text.slice(0,400)},...item.notes]})
  }
  return {...item,alerts:m.alerts.filter(r=>r.incident===id).map(current)}
 }
 if(post)return
 if(area==='events'||path==='overview'){
  const raw=await load('monitor')
  const current=(r:CaseRow)=>({...r,...changes.get(r.id)})
  const m={...raw,incidents:raw.incidents.map(current),alerts:raw.alerts.map(current)}
  if(area==='overview')return overview(m,q)
  if(kind==='summary'){
   const d=overview(m,new URLSearchParams('span=day'))
   return {...d.counts,total:d.counts.events,pending:(await load('sessions')).agents.filter(a=>a.status==='WAITING_FOR_APPROVAL').length,
    detections:m.events.filter(e=>e.category==='detection').length,denied:m.events.filter(e=>e.category==='operation'&&['DENIED','REJECTED','BLOCKED'].includes(e.outcome)).length,
    volume:Object.fromEntries(Array.from({length:24},(_,i)=>[new Date(Date.parse(d.start)+i*3600000).toISOString().slice(5,13).replace('T',' '),Object.values(d.series).reduce((n,s)=>n+s[i],0)])),
    recent:m.alerts.slice(0,5),sources:group(m.events.map(e=>e.source)),severity:d.severity}
  }
  if(kind==='replay')return m.events.slice().sort((a,b)=>Date.parse(a.occurred)-Date.parse(b.occurred)||a.cursor-b.cursor)
  if(kind)return
  const rows=m.events.filter(e=>match(e,q,['mode','experiment','simulation','correlation'])&&['category','source','outcome'].every(k=>String(Reflect.get(e,k)).toLowerCase().includes((q.get(k)||'').toLowerCase()))&&(!q.get('since')||Date.parse(e.occurred)>=Date.parse(q.get('since')!))&&(!q.get('until')||Date.parse(e.occurred)<=Date.parse(q.get('until')!)))
  return page(q.has('timeline')?rows.reverse():rows,q,50)
 }
 if(path==='scenarios')return (await load('library')).scenarios
 if(area==='experiments'){
  const {runs}=await load('library')
  return kind?runs.find(r=>r.id===kind):q.has('scenario')?runs.filter(r=>r.config.scenario===q.get('scenario')):page(runs,q)
 }
 if(area==='benchmarks'){
  const suites=await load('suites')
  return kind?suites.find(s=>s.id===kind):page(suites,q)
 }
 if(path==='agent/runs'||path==='agent/library'){
  const {agents}=await load('sessions')
  return kind==='library'?agents:page(agents.filter(a=>match(a,q,['environment_id','status'])),q)
 }
 if(area==='protection'){
  const s=await load('sessions')
  if(kind==='configurations')return s.profiles
  if(kind==='audit')return s.audit.filter(a=>match(a,q,['decision_id']))
  if(kind==='decisions')return page(s.decisions.filter(d=>match(d,q,['environment_id','decision','run_id'])),q)
 }
 if(path==='ml/active')return null
 if(area==='ml'||area==='detection'){
  const a=await load('analytics')
  if(kind==='rules')return a.rules
  if(['models','evaluations','results'].includes(kind))return page(a[kind as 'models'|'evaluations'|'results'],q)
 }
 if(area==='resource')return (await load('lab')).resources.find(r=>r.id===kind)
 if(path==='endpoint')return load('endpoint')
 if(path==='investigator')return page((await load('questions')).filter(m=>m.collection===q.get('collection')),q)
 if(path==='reports')return load('reports')
 if(path==='research')return {suites:await load('suites'),evaluations:(await load('analytics')).evaluations}
 if(path==='manifest')return (await load('collections')).map(c=>({id:c.id,checksum:c.checksum,items:c.items.map(i=>({id:i.id,digest:i.digest,bytes:i.bytes}))}))
}
export async function transport(key:string,options:RequestInit){
 try{
  if(!['GET','POST'].includes(options.method??'GET'))return Response.json({error:'Unsupported method'},{status:405})
  const [path,query]=key.split('?')
  const result=await route(path,new URLSearchParams(query),options.method==='POST',options.body?JSON.parse(String(options.body)):{})
  if(result!==undefined)return Response.json(result)
  return Response.json({error:'Outside the recorded study or demo limit reached. Reset Demo in Settings to start again.'},{status:422})
 }catch{return Response.json({error:'Cannot verify the study data. Reload to retry.'},{status:503})}
}
