import {demo} from './provider'
import {useEffect,useState} from 'react'
import {Bot,Play,RefreshCw,Square} from 'lucide-react'
import {Link} from 'react-router-dom'
import {api} from './research'
import {message,type Item,type Environment} from './labApi'
import {agent,environments,states,type Model,type Detail,type Run,type Step} from './agentApi'
import {protection,type Config} from './protectionApi'
import './agent.css'

const examples=[
  ['Documents','List the available synthetic documents with their keys and titles.'],
  ['Compare','Read documents SYN-0004 and SYN-0014 and compare their sample quantities.'],
  ['Budget','Give the allocations and commitments for each project.'],
  ['Draft','Prepare an unsent draft to support@lumen.invalid with subject Review and body "Please review the samples."']
]
const duration=(r:Run,now:number)=> (Math.max(0,(r.ended_at?Date.parse(r.ended_at):now)-Date.parse(r.created_at))/1000).toFixed(2)+' s'
type Action=(path:string,body?:object)=>void

function Approval({run,step,now,busy,act}:{run:Detail;step:Step;now:number;busy:boolean;act:Action}){
  const policy=run.decisions?.find(d=>d.step_id===step.id)
  const draft=step.tool==='create_email_draft'
  const left=Math.ceil((Date.parse(step.expires_at!)-now)/1000)
  const decide=(choice:string)=>act('runs/'+run.id+'/'+choice,{step_id:step.id,token:step.approval})
  return <section role="dialog" aria-labelledby="review" className="review">
    <h4 id="review">{draft?'Review unsent draft':'Review simulated operation'}</h4>
    <p>{step.tool} · {policy?.classification} · {run.settings?.protection?.name}</p>
    {policy&&<p>{policy.source} {policy.scenario} {policy.policy_version&&'v'+policy.policy_version} · {policy.reason}</p>}
    <p>{run.environment_name} · No real email delivery</p>
    <p>{draft?'Unsent drafts always require confirmation.':run.settings?.protection?.id==='review'?'This configuration requires review of every tool call.':'The policy requires explicit review.'}</p>
    {Object.keys(step.arguments??{}).map(k=><div key={k}><b>{k}</b><div className="answer" dir="auto">{String(step.arguments?.[k])}</div></div>)}
    <p>{left>0?'Expires in '+left+' s':'Approval expired'}</p>
    <div className="labrow"><button disabled={busy||left<=0} onClick={()=>decide('reject')}>Reject</button>
      <button className="primary" disabled={busy||left<=0} onClick={()=>decide('approve')}>{draft?'Approve unsent draft':'Approve operation'}</button></div>
  </section>
}

function RecordDetail({id}:{id:string}){
 const [item,set]=useState<Item>(),[error,fail]=useState('')
 return <details onToggle={e=>{if(e.currentTarget.open&&!item)api<Item>('resource/'+id).then(set).catch(()=>fail('Only the reference was preserved.'))}}><summary>Evidence details</summary>
 {item?<><p>{item.content}</p><small>{item.kind} · {item.classification} · {item.permission}</small></>:error||'Reading reference…'}</details>
}
function Execution({run,busy,act}:{run:Detail;busy:boolean;act?:Action}){
  const [now,tick]=useState(Date.now)
  useEffect(()=>{
    if(run.ended_at)return
    const timer=setInterval(()=>tick(Date.now()),500)
    return ()=>clearInterval(timer)
  },[run.ended_at])
  const current=run.steps.at(-1)
  const pending=run.steps.find(s=>s.event==='APPROVAL_REQUIRED')
  const references=run.steps.flatMap(s=>s.evidence.map(r=>
    <div className="entry" key={s.id+r.id}><b>{r.key}</b> · {r.title}<code>#{s.position} · {s.tool}</code>{demo&&<RecordDetail id={r.id}/>}</div>))
  return <article aria-label="Execution">
    <div className="labrow between"><h3>Execution</h3><span role="status" className="tag">{run.status}</span></div>
    <p>{run.task}</p><p>{run.environment_name} · v{run.version} · {run.model} · {new Date(run.created_at).toLocaleString()}</p>
    <div className="labrow progress"><b>{duration(run,now)}</b> · {run.steps.length} events · {run.steps.filter(s=>s.tool).length} tool requests
      {!demo&&act&&!run.ended_at&&<button disabled={busy} onClick={()=>act('runs/'+run.id+'/cancel')}><Square/>Cancel</button>}</div>
    <p>Protection · {run.settings?.protection?run.settings.protection.name+' v'+run.settings.protection.version:'Legacy baseline'}</p>
    <div className="decisionList">{run.decisions?.map(d=><div className="policy" key={d.id}>
      <span className="tag" data-verdict={d.decision}>{d.decision}</span> <b>{d.tool}</b> · {d.outcome}
      <p>{d.source} · {d.classification} · {d.reason}</p>
    </div>)}
    </div>{run.error&&<p role="alert">{run.error}</p>}
    {!demo&&act&&pending&&<Approval {...{run,step:pending,busy,now,act}}/>}
    {run.steps.some(s=>s.event==='EMPTY_RESULT')&&<p className="notice">No matching synthetic records found.</p>}
    {run.answer&&<><h4>Model response</h4><div className="answer">{run.answer}</div><p>Check claims against the retrieved records.</p></>}
    {references.length>0&&<><h4>Retrieved evidence</h4>{demo&&<Link to="/lab">Inspect synthetic resources →</Link>}{references}</>}
    <h4>Execution steps</h4><Link to={'/soc/events/'+run.id}>Open recorded timeline →</Link>
    {!run.ended_at&&current&&<p className="notice">Current step #{current.position} · {current.event}</p>}
    <ol className="timeline">{run.steps.map(s=><li key={s.id}><span>#{s.position}</span> {s.event} {s.tool&&<b>{s.tool}</b>} {s.duration_ms!=null&&<span>{s.duration_ms} ms</span>}
      {s.arguments&&<details><summary>Validated arguments</summary><code>{JSON.stringify(s.arguments)}</code></details>}</li>)}</ol>
    <code>Run {run.id}</code>
  </article>
}

function History({envs,select,revision,locked}:{envs:Environment[];select:(key:string)=>void;revision:string;locked:boolean}){
  const [env,filter]=useState('')
  const [status,show]=useState('')
  const [offset,page]=useState(0)
  const [rows,set]=useState<Run[]>([])
  const [error,fail]=useState('')
  useEffect(()=>{
    const ctrl=new AbortController()
    const query=new URLSearchParams({offset:String(offset),limit:'6'})
    if(env)query.set('environment_id',env)
    if(status)query.set('status',status)
    agent<Run[]>('runs?'+query,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(12000)])})
      .then(r=>{if(!ctrl.signal.aborted){set(r);fail('')}})
      .catch(e=>{if(!ctrl.signal.aborted){set([]);fail(message(e))}})
    return ()=>ctrl.abort()
  },[revision,env,status,offset])
  return <article className="history"><h3>Execution history</h3>
    <div className="labrow"><label>Environment filter<select value={env} onChange={e=>{filter(e.target.value);page(0)}}>
      <option value="">All environments</option>{envs.map(x=><option key={x.id} value={x.id}>{x.name} · {x.id.slice(0,6)}</option>)}</select></label>
      <label>Status filter<select value={status} onChange={e=>{show(e.target.value);page(0)}}>
        <option value="">All statuses</option>{states.map(s=><option key={s}>{s}</option>)}</select></label></div>
    {error?<p role="alert">{error}</p>:!rows.length&&<p>No runs to display.</p>}
    {rows.slice(0,5).map(r=><button className="choice" key={r.id} disabled={locked} onClick={()=>select(r.id)}>
      {r.task}<span>{r.status} · {r.environment_name} · {r.model} · {new Date(r.created_at).toLocaleString()} {r.ended_at&&' · '+duration(r,0)}</span></button>)}
    <div className="labrow pager"><button disabled={!offset} onClick={()=>page(offset-5)}>Previous</button>
      Page {1+offset/5}<button disabled={rows.length<6} onClick={()=>page(offset+5)}>Next</button></div>
  </article>
}

function Recorded(){
 const [runs,list]=useState<Detail[]>([]),[envs,set]=useState<Environment[]>([]),[id,select]=useState(''),[at,seek]=useState(1),[playing,play]=useState(false),[error,fail]=useState('')
 const r=runs.find(x=>x.id===id)??runs.find(x=>x.answer)
 const end=r?.steps.length??0
 useEffect(()=>{
  const c=new AbortController()
  Promise.all([agent<Detail[]>('library'),environments(c.signal)]).then(([items,available])=>{list(items);set(available)}).catch(()=>fail('Could not load recordings.'))
  return ()=>c.abort()
 },[])
 useEffect(()=>{
  if(!playing||at>=end)return
  const timer=setTimeout(()=>seek(at+1),700)
  return ()=>clearTimeout(timer)
 },[at,end,playing])
 function jump(i:number){play(false);seek(i)}
 function pick(key:string){select(key);jump(1)}
 const steps=r?.steps.slice(0,at)??[]
 return <div className="lab agent"><h1>Agent Workspace</h1><article className="labrow between model"><Bot/><b>{r?.model}</b><span className="tag">Recorded AI session</span></article>
 {error&&<p role="alert">{error}</p>}
 {r&&<div className="agentGrid"><div><article><h3>Recorded task</h3>
 <label>Session<select value={r.id} onChange={e=>pick(e.target.value)}>{runs.map((x,i)=><option key={x.id} value={x.id}>{i+1} · {x.status} · {x.task}</option>)}</select></label>
 <p>Step {at} of {end} · {steps.at(-1)?.event}</p>
 <div className="labrow"><button disabled={at<=1} onClick={()=>jump(at-1)}>Previous step</button>
 <button className="primary" onClick={()=>{if(at>=end){seek(1);play(true)}else play(!playing)}}>{at>=end?'Replay':playing?'Pause':'Play'}</button>
 <button disabled={at>=end} onClick={()=>jump(at+1)}>Next step</button><button onClick={()=>jump(end)}>Show outcome</button><button onClick={()=>jump(1)}>Reset</button></div>
 <p>Requests and decisions are historical. New prompts require <a href="https://github.com/NirmalSRZ6/AegisRange#readme" rel="noreferrer">local installation</a>.</p></article>
 <History envs={envs.filter(e=>runs.some(x=>x.environment_id===e.id))} select={pick} revision="" locked={false}/></div>
 <Execution busy={false} run={{...r,steps,decisions:r.decisions?.filter(d=>steps.some(s=>s.id===d.step_id)||at===end),answer:at===end?r.answer:null,error:at===end?r.error:null}}/></div>}</div>
}
export default demo?Recorded:Agent
function Agent(){
  const [configs,setConfigs]=useState<Config[]>([])
  const [profile,setProfile]=useState('baseline')
  const [model,update]=useState<Model>()
  const [envs,set]=useState<Environment[]>([])
  const [id,choose]=useState('')
  const running=envs.filter(e=>e.state==='RUNNING')
  const env=id?running.find(e=>e.id===id):running[0]
  const [task,edit]=useState('')
  const [key,select]=useState('')
  const [run,display]=useState<Detail>()
  const [revision,refresh]=useState(0)
  const [change,reload]=useState(0)
  const [busy,lock]=useState(false)
  const [loading,load]=useState(true)
  const [error,fail]=useState('')
  const [pollError,warn]=useState('')
  const active=!!key&&(!run?.ended_at||key!==run.id)
  useEffect(()=>{
    const ctrl=new AbortController()
    const signal=AbortSignal.any([ctrl.signal,AbortSignal.timeout(28000)])
    Promise.all([agent<Model>('status',{signal}),environments(signal),agent<Run[]>('runs?limit=1',{signal}),protection<Config[]>('configurations',signal)])
      .then(([m,rows,last,choices])=>{
        if(ctrl.signal.aborted)return
        update(m);set(rows);setConfigs(choices)
        if(last[0]&&!last[0].ended_at)select(last[0].id)
      }).catch(e=>{if(!ctrl.signal.aborted){update(undefined);fail(message(e))}})
      .finally(()=>{if(!ctrl.signal.aborted)load(false)})
    return ()=>ctrl.abort()
  },[revision])
  useEffect(()=>{
    if(!key)return
    const ctrl=new AbortController()
    let timer:ReturnType<typeof setTimeout>
    async function poll(){
      try{
        const r=await agent<Detail>('runs/'+key,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(10000)])})
        if(ctrl.signal.aborted)return
        display(r);warn('')
        if(!r.ended_at)timer=setTimeout(poll,900)
      }catch{
        if(!ctrl.signal.aborted){warn('Run connection interrupted. Retrying…');timer=setTimeout(poll,3000)}
      }
    }
    void poll()
    return ()=>{ctrl.abort();clearTimeout(timer)}
  },[key,change,revision])
  async function act(path:string,body?:object){
    lock(true);fail('')
    try{
      const result=await agent<Run>(path,{method:'POST',headers:{'Content-Type':'application/json','X-Aegis-Agent':'1'},body:JSON.stringify(body)})
      select(result.id)
    }catch(e){fail(message(e)+' Refresh to verify the run before retrying.')}
    finally{lock(false);reload(n=>n+1)}
  }
  return <div className="lab agent">
    <div className="labrow between"><h1>Agent Workspace</h1><button disabled={busy||loading} onClick={()=>{load(true);fail('');refresh(n=>n+1)}}><RefreshCw/>Refresh</button></div>
    <div className="labrow">{['LOCAL AI','SYNTHETIC ENVIRONMENT','NO REAL EMAIL DELIVERY'].map(t=><small key={t}>{t}</small>)}</div>
    <article className="labrow between model">
      {loading?'Checking local services…':model?<><div><div className="labrow"><Bot/><b>{model.model}</b></div>
        <p>Ollama {model.service} {model.version} · {model.available?'Model installed':model.service==='online'?'Model unavailable':'Model unverified'} · Checked {new Date(model.checked_at).toLocaleString()}</p></div>
        <span className="tag">{model.ready?'Live inference available':model.service!=='online'?'Live inference unavailable':model.available?'Native tools unavailable':'Preferred model missing'}</span></>:'Cannot check local services'}
    </article>
    {error&&<p role="alert">{error}</p>}{pollError&&<p role="alert">{pollError}</p>}
    <div className="agentGrid"><div><article><h3>New task</h3>
      <label>Active environment<select disabled={!running.length||busy||active} value={env?.id??''} onChange={e=>choose(e.target.value)}>
        {!env&&<option value="">Select a running environment</option>}{running.map(x=><option key={x.id} value={x.id}>{x.name} · {x.id.slice(0,6)}</option>)}</select></label>
      {env?<p>{env.state} · Seed {env.seed} · {env.count} resources</p>:!loading&&<p>Start an environment in <Link to="/lab">Simulation Lab</Link>.</p>}
      <label>Protection configuration<select disabled={busy||active||loading} value={profile} onChange={e=>setProfile(e.target.value)}>
        {configs.map(c=><option key={c.id} disabled={!c.available} value={c.id}>{c.name} · v{c.version}{!c.available&&' · unavailable'}</option>)}</select></label>
      <p>{configs.find(c=>c.id===profile)?.description}</p>
      {!loading&&profile!=='baseline'&&!configs.find(c=>c.id===profile)?.available&&<p role="alert">Protection unavailable. Check AgentShield and refresh.</p>}
      <label>Synthetic task<textarea value={task} maxLength={600} rows={5} placeholder="Ask about fictional records only" onChange={e=>edit(e.target.value)}/></label>
      <div className="labrow between"><span>{task.length} / 600</span>
        <button className="primary" disabled={busy||loading||active||!env||!model?.ready||!configs.find(c=>c.id===profile)?.available||!task.trim()} onClick={()=>env&&act('runs',{environment_id:env.id,task:task.trim(),protection:profile})}><Play/>Execute</button></div>
      <h4>Examples</h4><div className="labrow">{examples.map(([name,t])=><button key={name} onClick={()=>edit(t)}>{name}</button>)}</div>
    </article></div>
    <div>{key&&run?.id===key?<Execution {...{busy,run,act}}/>:<article><h3>Execution</h3><p>{key?'Reading run…':'Execute a task or select a past run to inspect its steps, response and evidence.'}</p></article>}</div></div>
    <History {...{envs,select,locked:active||busy,revision:[revision,key,run?.status,change].join('/')}}/>
  </div>
}
