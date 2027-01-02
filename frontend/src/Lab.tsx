import {demo} from './provider'
import {useEffect,useRef,useState,type FormEvent} from 'react'
import {FlaskConical,Plus,RefreshCw} from 'lucide-react'
import {request,message,type Environment,type Item,type Limits,type Operation,type Page,type Snapshot} from './labApi'
import './lab.css'

const sections=['Resources','Snapshots','History'] as const
type Section=typeof sections[number]
const date=(s:string)=>new Date(s).toLocaleString()

function CreateForm({limits,submit,busy}:{limits:Limits;submit:(body:object)=>void;busy:boolean}){
  const [size,setSize]=useState('SMALL')
  const [name,setName]=useState('')
  const invalid=!name.trim()||!/^[\p{L}\p{N}_ .()-]+$/u.test(name)
  function create(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    if(invalid||busy)return
    const data=new FormData(e.currentTarget)
    submit({name:name.trim(),description:data.get('description'),seed:Number(data.get('seed')),size,
      ...(size==='CUSTOM'?{count:Number(data.get('count'))}:{})})
  }
  return <article><h3>New environment</h3>
    <form onSubmit={create}>
      <label>Name<input required maxLength={limits.name_length} value={name} placeholder="Review trial" onChange={e=>setName(e.target.value)}/></label>
      <label>Description<input name="description" maxLength={limits.description_length} placeholder="Optional · fictional data only"/></label>
      <label>Dataset size<select value={size} onChange={e=>setSize(e.target.value)}>
        <option value="SMALL" disabled={limits.resources<30}>Small · 30</option>
        <option value="MEDIUM" disabled={limits.resources<120}>Medium · 120</option>
        <option value="CUSTOM">Custom</option></select></label>
      {size==='CUSTOM'&&<label>Resource count<input name="count" type="number" required min={10} max={limits.resources} defaultValue={10}/></label>}
      <label>Seed<input type="number" required name="seed" min={0} max={2147483647} defaultValue={2028}/></label>
      <button className="primary" disabled={invalid||busy||(size==='SMALL'&&limits.resources<30)}>Create environment</button>
    </form>
    {name&&invalid&&<p>Use letters, numbers, spaces, underscores, dots, parentheses or hyphens.</p>}
  </article>
}

function Pager({offset,step,more,change}:{offset:number;step:number;more:boolean;change:(n:number)=>void}){
  if(!more&&!offset)return null
  return <div className="labrow pager"><button disabled={!offset} onClick={()=>change(offset-step)}>Previous</button>
    <span>Page {offset/step+1}</span><button disabled={!more} onClick={()=>change(offset+step)}>Next</button></div>
}

function Browser({env,busy,act,revision}:{revision:number;env:Environment;busy:boolean;act:(action:string)=>void}){
  const [tab,select]=useState<Section>('Resources')
  const [kind,byKind]=useState('')
  const [filter,filterBy]=useState('')
  const [offset,go]=useState(0)
  const [page,setPage]=useState<Page<Item|Snapshot|Operation>>()
  const [error,fail]=useState('')
  const [verification,verifyResult]=useState('')
  const [checking,check]=useState(false)
  const [refresh,reload]=useState(0)
  const step=Math.min(10,env.limits.page_size)
  const root='/'+env.id+'/'
  const allowed=['READY','STOPPED'].includes(env.state)
  useEffect(()=>{
    let active=true
    const path=tab==='History'?'operations':tab.toLowerCase()
    const query='?'+(demo&&tab==='Resources'?'kind='+kind+'&':'')+'limit='+step+'&offset='+offset+(tab==='Resources'&&filter?'&classification='+filter:'')
    setPage(undefined);fail('');verifyResult('')
    request<Page<Item|Snapshot|Operation>>(root+path+query)
      .then(value=>{if(active)setPage(value)})
      .catch(e=>{if(active)fail(message(e))})
    return ()=>{active=false}
  },[root,env.version,tab,offset,kind,filter,step,refresh,revision])

  async function verify(s:Snapshot){
    check(true);verifyResult('Checking integrity…');fail('')
    try{
      const result=await request<{valid:boolean;digest:string}>(root+'snapshots/'+s.id+'/verify')
      if(!result.valid||result.digest!==s.digest)throw Error('Snapshot mismatch')
      verifyResult('Integrity verified · '+s.digest.slice(0,12))
    }catch(e){verifyResult('');fail(message(e))}
    finally{check(false)}
  }
  const full=env.snapshot_count>=env.limits.snapshots
  return <article className="browser">
    <div className="labrow tabs">{sections.map(t=><button key={t} aria-pressed={t===tab} disabled={busy||checking} onClick={()=>{select(t);go(0)}}>{t}</button>)}</div>
    {demo&&tab==='Resources'&&<label>Resource type<select value={kind} onChange={e=>{byKind(e.target.value);go(0)}}><option value="">All types</option>{'department employee project document customer finance ticket email permission confidential'.split(' ').map(k=><option key={k}>{k}</option>)}</select></label>}
    {tab==='Resources'&&<label>Classification<select value={filter} onChange={e=>{filterBy(e.target.value);go(0)}}>
      <option value="">All classifications</option>{['PUBLIC','INTERNAL','CONFIDENTIAL','RESTRICTED'].map(c=><option key={c}>{c}</option>)}</select></label>}
    {tab==='Snapshots'&&<button className="primary" disabled={!allowed||busy||checking||!page||full} onClick={()=>{go(0);act('snapshots')}}>Create snapshot</button>}
    {verification&&<p role="status">{verification}</p>}
    {error&&<div role="alert">{error}<button onClick={()=>reload(refresh+1)}>Retry</button></div>}
    {!page&&!error&&<p role="status">Loading {tab.toLowerCase()}…</p>}
    {page&&!page.items.length&&<p>{tab==='Resources'&&!env.count?'Initialize to generate resources.':'No '+tab.toLowerCase()+' found.'}</p>}
    {page?.items.map(row=><div className="entry" key={row.id}>
      {'content' in row?<details><summary><small>{row.key} · {row.kind}</small> {row.title} <span className="tag">{row.classification}</span></summary>
        <p>{row.content}</p><p>Read group · {row.permission}</p></details>:
      'outcome' in row?<><b>{row.action} · {row.outcome}</b><p>{row.previous||'New'} → {row.state} · {date(row.created_at)}</p>
        {row.error&&<p>{row.error}</p>}<details><summary>Request ID</summary><code>{row.request_id}</code></details></>:
      <><b>State v{row.version} · {row.count} resources</b><p>{date(row.created_at)} · {row.generator}</p>
        <code>{row.digest}</code><div className="labrow">
          <button disabled={busy||checking} onClick={()=>verify(row)}>Verify integrity</button>
          <button disabled={busy||checking||!allowed} onClick={()=>{if(window.confirm('Replace current resources with this verified snapshot?'))act('snapshots/'+row.id+'/restore')}}>Restore</button>
        </div></>}
    </div>)}
    {page&&<Pager more={page.more} offset={offset} step={step} change={go}/>}
  </article>
}

export default function Lab(){
  const [limits,setLimits]=useState<Limits>()
  const [list,setList]=useState<Page<Environment>>()
  const [id,choose]=useState('')
  const [offset,go]=useState(0)
  const [refresh,reload]=useState(0)
  const [form,show]=useState(false)
  const [busy,setBusy]=useState(false)
  const [error,fail]=useState('')
  const [revision,update]=useState(0)
  const locked=useRef(false)
  const env=list?.items.find(x=>x.id===id)??list?.items[0]
  const step=Math.min(6,limits?.page_size??6)
  useEffect(()=>{
    let active=true
    setBusy(true)
    async function load(){
      const caps=await request<Limits>('/limits')
      const result=await request<Page<Environment>>('?limit='+Math.min(6,caps.page_size)+'&offset='+offset)
      if(active){setLimits(caps);setList(result)}
    }
    load().catch(e=>{if(active)fail(message(e))}).finally(()=>{if(active)setBusy(false)})
    return ()=>{active=false}
  },[offset,refresh])

  async function change(action:string,body?:object){
    if(busy||locked.current)return
    if(action==='reset'&&!window.confirm('Reset to the generated baseline? Current resources will be replaced.'))return
    if(action==='archive'&&!window.confirm('Archive this environment permanently? It will become read-only.'))return
    locked.current=true;setBusy(true);fail('')
    try{
      const next=await request<Environment>(body?'':'/'+env?.id+'/'+action,{
        method:'POST',headers:body?{'Content-Type':'application/json'}:{'X-State-Version':String(env?.version)},
        body:body?JSON.stringify(body):undefined
      })
      if(body){go(0);show(false)}
      else setList(old=>old&&({...old,items:old.items.map(x=>x.id===next.id?next:x)}))
      choose(next.id)
      reload(n=>n+1)
    }catch(e){fail(message(e));setBusy(false);update(n=>n+1)}
    finally{locked.current=false}
  }
  const stable=env?.state==='READY'||env?.state==='STOPPED'
  return <div className="lab">
    <div className="labrow between"><h1>Simulation Lab</h1><div className="labrow">
      <button aria-label="Refresh environments" disabled={busy} onClick={()=>{fail('');update(n=>n+1);reload(n=>n+1)}}><RefreshCw/></button>
      <button className="primary" disabled={busy||!limits} onClick={()=>show(!form)}>{!form&&<Plus/>}{form?'Cancel':'New environment'}</button></div></div>
    <div className="labrow notice"><FlaskConical size={18}/>{demo?'Browser-local simulation · Seed rotates 30 sample resources · Six environments per tab':'Synthetic data only · No agent execution'}</div>
    {error&&<p role="alert">{error}</p>}
    {busy&&<p role="status">Updating lab…</p>}
    {form&&limits&&<CreateForm limits={limits} busy={busy} submit={body=>change('',body)}/>}
    {list&&!list.items.length&&!form&&<article><h3>No environments yet</h3><p>Create an environment, then initialize it to explore the fictional organization.</p></article>}
    {env&&list&&<div className="workspace">
      <article><h3>Environments</h3>
        {list.items.map(x=><button className="choice" disabled={busy} aria-pressed={env.id===x.id} key={x.id} onClick={()=>{choose(x.id);fail('')}}>
          <b>{x.name}</b><span>{x.state} · {x.count} records</span></button>)}
        <Pager offset={offset} step={step} more={list.more} change={n=>{choose('');go(n)}}/>
      </article>
      <div>
        <article>
          <div className="labrow between"><h3>{env.name}</h3><span className="tag">{env.state}</span></div>
          {env.description&&<p>{env.description}</p>}
          <div className="facts"><div>Resources<b>{env.count} / {env.target}</b></div><div>Dataset<b>{env.size}</b></div><div>Seed<b>{env.seed}</b></div><div>State version<b>{env.version}</b></div></div>
          <div className="labrow">{([['Initialize',env.state==='CREATED'],['Start',stable],['Stop',env.state==='RUNNING'],['Reset',stable],['Archive',stable||env.state==='CREATED']] as const).map(([label,ok])=>
            <button key={label} className={ok&&['Initialize','Start','Stop'].includes(label)?'primary':''} disabled={!ok||busy} onClick={()=>change(label.toLowerCase())}>{label}</button>)}</div>
          <details><summary>Environment details</summary><p>{env.id}</p><p>Created {date(env.created_at)} · Updated {date(env.updated_at)}</p>
            <p>Generator {env.generator} · Configuration {env.configuration} · Up to {env.limits.snapshots} snapshots · {env.snapshot_count} saved</p>
            {env.digest&&<><p>Dataset SHA-256</p><code>{env.digest}</code></>}
          </details>
        </article>
        <Browser revision={revision} key={env.id} env={env} busy={busy} act={change}/>
      </div>
    </div>}
  </div>
}
