import type {Environment,Item,Snapshot,Operation,State} from './labApi'
import {sha} from './digest'
type Study={environment:Environment;resources:Item[]}
type Workspace={env:Environment;resources:Item[];history:Operation[];snapshots:(Snapshot&{resources:Item[]})[]}
const spaces:Workspace[]=[]
const uuid=()=>crypto.randomUUID()
const now=()=>new Date().toISOString()
function record(w:Workspace,action:string,previous:State|null){
 w.history.unshift({action,previous,state:w.env.state,outcome:'SUCCESS',id:uuid(),created_at:now(),error:null,request_id:uuid()})
 w.history.length=Math.min(50,w.history.length)
}
function bounded(rows:unknown[],q:URLSearchParams){
 const offset=Number(q.get('offset'))||0,limit=Math.min(50,Number(q.get('limit'))||50)
 return {items:rows.slice(offset,offset+limit),more:offset+limit<rows.length}
}
export async function lab(study:Study,[id,action,sid,op]:string[],q:URLSearchParams,post:boolean,body:Record<string,unknown>){
 const limits={...study.environment.limits,resources:study.resources.length,snapshots:5}
 if(!spaces.length){
  const env={...study.environment,limits,description:'Recorded baseline · temporary copy',configuration:'Public sample',snapshot_count:0,digest:null}
  spaces.push({env,resources:study.resources,history:[],snapshots:[]})
 }
 if(id==='limits'&&!post)return limits
 if(!id){
  if(!post)return bounded(spaces.map(s=>s.env),q)
  const target=Number(body.count??30),seed=Number(body.seed)
  if(spaces.length>=6||!Number.isInteger(target)||target<10||target>30||!Number.isInteger(seed)||seed<0||seed>2147483647||!String(body.name??'').trim())return
  const env:Environment={...study.environment,limits,id:uuid(),name:String(body.name).slice(0,64),description:String(body.description??'').slice(0,300),state:'CREATED',seed,target,size:target===30?'SMALL':'CUSTOM',count:0,digest:null,snapshot_count:0,version:1,created_at:now(),updated_at:now(),generator:'Sample rotation v1',configuration:'Seeded browser subset'}
  const w={env,resources:[],history:[],snapshots:[]}
  spaces.unshift(w)
  record(w,'Create',null)
  return env
 }
 const w=spaces.find(s=>s.env.id===id)
 if(!w)return
 const {env,snapshots}=w,previous=env.state
 const snapshot=snapshots.find(s=>s.id===sid)
 if(!post){
  if(action==='resources')return bounded(w.resources.filter(r=>(!q.get('classification')||q.get('classification')===r.classification)&&(!q.get('kind')||q.get('kind')===r.kind)),q)
  if(action==='operations')return bounded(w.history,q)
  if(action==='snapshots'&&!sid)return bounded(snapshots,q)
  if(action==='snapshots'&&snapshot&&op==='verify'){
   const digest=await sha(JSON.stringify(snapshot.resources))
   return {digest,valid:digest===snapshot.digest}
  }
  return
 }
 const stable=['READY','STOPPED'].includes(previous)
 if(action==='initialize'&&previous==='CREATED'||action==='reset'&&stable){
  const pool=study.resources
  w.resources=env.id===study.environment.id?pool:Array.from({length:env.target},(_,i)=>pool[(i+env.seed)%pool.length])
  env.count=w.resources.length
  env.state='READY'
 }else if(action==='start'&&stable)env.state='RUNNING'
 else if(action==='stop'&&previous==='RUNNING')env.state='STOPPED'
 else if(action==='archive'&&(stable||previous==='CREATED'))env.state='ARCHIVED'
 else if(action==='snapshots'&&stable&&!sid&&snapshots.length<limits.snapshots){
  snapshots.unshift({id:uuid(),created_at:now(),version:env.version,count:env.count,digest:await sha(JSON.stringify(w.resources)),generator:env.generator,resources:w.resources.slice()})
  env.snapshot_count=snapshots.length
 }else if(action==='snapshots'&&stable&&snapshot&&op==='restore'&&await sha(JSON.stringify(snapshot.resources))===snapshot.digest){
  w.resources=snapshot.resources.slice()
  env.state='READY'
 }else return
 env.version++
 env.digest=await sha(JSON.stringify(w.resources))
 env.updated_at=now()
 record(w,op||action,previous)
 return env
}
