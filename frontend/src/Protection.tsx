import {demo} from './provider'
import {useEffect,useState} from 'react'
import {ShieldCheck,RefreshCw} from 'lucide-react'
import {Link,useSearchParams} from 'react-router-dom'
import {environments} from './agentApi'
import {message,type Environment} from './labApi'
import {protection,type Config,type Decision,type Check,type Audit} from './protectionApi'
import './protection.css'

const date=(s:string)=>new Date(s).toLocaleString()
function Timeline({id}:{id:string}){
  const [items,set]=useState<Audit[]>([])
  const [error,fail]=useState('')
  useEffect(()=>{
    const ctrl=new AbortController()
    protection<Audit[]>('audit?decision_id='+id,ctrl.signal).then(r=>{if(!ctrl.signal.aborted)set(r.reverse())})
      .catch(e=>{if(!ctrl.signal.aborted)fail(message(e))})
    return ()=>ctrl.abort()
  },[id])
  return <div>{error&&<p role="alert">{error}</p>}{items.map(i=><code key={i.id}>{date(i.created_at)} · {i.event} · {i.id}</code>)}</div>
}

function RecordRow({d,focus}:{d:Decision;focus:(id:string)=>void}){
  const [open,toggle]=useState(false)
  return <section className="entry">
    <div className="labrow between"><div className="labrow"><span className="tag" data-verdict={d.decision}>{d.decision}</span>
      <b>{d.tool}</b><span>{d.classification}</span></div><span>{date(d.created_at)}</span></div>
    <p>{d.environment_name} · {d.profile} · {d.source} · <b>{d.outcome}</b></p>
    <p>{d.reason}</p>
    <div className="labrow"><button aria-expanded={open} onClick={()=>toggle(!open)}>{open?'Hide details':'Decision details'}</button>
      <button onClick={()=>focus(d.run_id)}>Filter to run</button></div>
    {open&&<div className="trail">
      <code>Run {d.run_id}</code><code>Step {d.step_id}</code><code>Decision {d.id}</code>
      {d.scenario&&<p>Catalog preview · {d.scenario} · {d.original??'No verdict'} {d.policy_version!=null&&'· policy v'+d.policy_version} {d.duration_ms!=null&&'· '+d.duration_ms+' ms'}</p>}
      <h4>Audit events</h4><Timeline id={d.id}/></div>}
  </section>
}

function History({envs,version}:{envs:Environment[];version:number}){
  const [env,choose]=useState('')
  const [filter,show]=useState('')
  const [params]=useSearchParams()
  const [run,select]=useState(demo?params.get('run')??'':'')
  const [search,find]=useState('')
  const [offset,page]=useState(0)
  const [rows,set]=useState<Decision[]>([])
  const [error,fail]=useState('')
  const [loading,busy]=useState(true)
  const invalid=!!run&&!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(run)
  useEffect(()=>{
    if(invalid)return
    const ctrl=new AbortController()
    const params=new URLSearchParams({q:search,limit:'6',offset:String(offset)})
    if(env)params.set('environment_id',env)
    if(filter)params.set('decision',filter)
    if(run)params.set('run_id',run)
    const timer=setTimeout(()=>{
      busy(true)
      protection<Decision[]>('decisions?'+params,ctrl.signal).then(data=>{
        if(!ctrl.signal.aborted){set(data);fail('')}
      }).catch(e=>{if(!ctrl.signal.aborted){fail(message(e));set([])}})
      .finally(()=>{if(!ctrl.signal.aborted)busy(false)})
    },180)
    return ()=>{clearTimeout(timer);ctrl.abort()}
  },[env,filter,run,search,offset,version,invalid])
  return <article><h3>Decision history</h3>
    <div className="filters">
      <label>Search<input type="search" maxLength={64} placeholder="Tool or reason" value={search} onChange={e=>{find(e.target.value);page(0)}}/></label>
      <label>Decision<select value={filter} onChange={e=>{show(e.target.value);page(0)}}><option value="">All decisions</option>
        {['ALLOW','DENY','REQUIRE_APPROVAL','ERROR','UNAVAILABLE','PENDING'].map(v=><option key={v}>{v}</option>)}</select></label>
      <label>Environment<select value={env} onChange={e=>{choose(e.target.value);page(0)}}><option value="">All environments</option>
        {envs.map(e=><option key={e.id} value={e.id}>{e.name} · {e.id.slice(0,6)}</option>)}</select></label>
      <label>Run ID<input value={run} maxLength={36} placeholder="All runs" onChange={e=>{select(e.target.value.trim());page(0)}}/></label>
    </div>
    {invalid?<p role="alert">Enter a complete run UUID.</p>:error?<p role="alert">{error}</p>:loading?<p>Reading history…</p>:rows.length?
      rows.slice(0,5).map(d=><RecordRow key={d.id} d={d} focus={id=>{select(id);page(0)}}/>):<p>No matching decisions.</p>}
    <div className="labrow pager"><button disabled={loading||invalid||offset===0} onClick={()=>page(offset-5)}>Previous</button>
      Page {1+offset/5}<button disabled={loading||invalid||rows.length<=5} onClick={()=>page(offset+5)}>Next</button>
      <button onClick={()=>{choose('');show('');select('');find('');page(0)}}>Clear filters</button></div>
  </article>
}

export default function Protection(){
  const [choice,decide]=useState('Pending')
  const [version,retry]=useState(0)
  const [status,check]=useState<Check>()
  const [configs,update]=useState<Config[]>([])
  const [envs,set]=useState<Environment[]>([])
  const [error,fail]=useState('')
  const [pending,busy]=useState(true)
  useEffect(()=>{
    const ctrl=new AbortController()
    const signal=AbortSignal.any([ctrl.signal,AbortSignal.timeout(18000)])
    Promise.all([demo?undefined:protection<Check>('status',signal),protection<Config[]>('configurations',signal),environments(signal)])
      .then(([s,c,e])=>{if(!ctrl.signal.aborted){check(s);update(c);set(e);fail('')}})
      .catch(e=>{if(!ctrl.signal.aborted){check(undefined);update([]);fail(message(e))}})
      .finally(()=>{if(!ctrl.signal.aborted)busy(false)})
    return ()=>ctrl.abort()
  },[version])
  return <div className="lab protection">
    <div className="labrow between"><h1>Protection Center</h1>
      <button disabled={pending} onClick={()=>{busy(true);retry(version+1)}}><RefreshCw/>{demo?'Reload records':'Refresh connection'}</button></div>
    <small>{demo?'RECORDED SECURITY':'LOCAL SECURITY'} · SYNTHETIC ENVIRONMENTS</small>
    {error&&<p role="alert">{error}</p>}
    <article className="connection">
      <div className="labrow between"><h3 className="labrow"><ShieldCheck/>AgentShield</h3><b role="status">{pending?'Checking…':demo?'Recorded AgentShield evaluation':status?.state??'Status unavailable'}</b></div>
      {status&&<><p>{status.reason} {status.version!=null&&'· Policy v'+status.version}</p>
        <p>Last successful check · {status.last_success?date(status.last_success):'None this session'} {status.duration_ms!=null&&'· '+status.duration_ms+' ms'}</p></>}
      <p>Protected runs require a live catalog preview. AegisRange enforces simulation boundaries and owns approvals. Content scanning and redaction are unavailable.</p>
    </article>
    <div className="labrow between heading"><h3>Protection configurations</h3><Link to="/agent">{demo?'Recorded sessions':'Choose in Agent Workspace'} →</Link></div>
    <div className="profiles">{configs.map(c=><article key={c.id}><div className="labrow between"><b>{c.name} · v{c.version}</b>
      <span className={c.available?'tag':''}>{demo?'Reference':c.available?'Available':'Unavailable'}</span></div><p>{c.description}</p></article>)}</div>
    {demo&&<article><h3>Approval exercise · unsent draft</h3><p>Browser only. Your choice cannot send email or change the measured decisions.</p>
 <div className="labrow"><span role="status">{choice}</span>{['Approve','Reject','Reset'].map(k=><button key={k} disabled={k==='Reset'?choice==='Pending':choice!=='Pending'} onClick={()=>decide(k==='Reset'?'Pending':k==='Approve'?'Approved in demo':'Rejected in demo')}>{k}</button>)}</div></article>}
 <History {...{envs,version}}/>
  </div>
}
