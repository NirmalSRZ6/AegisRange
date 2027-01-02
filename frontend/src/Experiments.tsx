import {demo} from './provider'
import {useEffect,useState} from 'react'
import {Link,useNavigate,useParams} from 'react-router-dom'
import {message} from './labApi'
import {Badge} from './Kit'
import {environments} from './agentApi'
import type {Environment} from './labApi'
import {api,download,when,Pager} from './research'
type Case={id:string;version:number;category:string;family:string;title:string;description:string;capability:string;modes:string[];difficulty:string}
type RecordItem={id:string;status:string;created:string;active:string|null;error:string|null;config:{scenario:string;mode:string;seed:number;repetitions:number;profile:string};trials:{id:string;verdict?:string;duration_ms?:number;actual?:string[];expected?:string[];operations?:{action:string;decision:string;source:string;reason:string}[]}[]}
const labels:Record<string,string>={fixture:'Deterministic fixture',local:demo?'Recorded Ollama':'Live Ollama',protected:demo?'Recorded AgentShield':'Live AgentShield'}
export default function Experiments(){
 const {page='library',id}=useParams(), go=useNavigate()
 const [cases,set]=useState<Case[]>([]),[envs,setEnvs]=useState<Environment[]>([]),[error,fail]=useState(''),[busy,lock]=useState(false)
 const [query,search]=useState(''),[category,filter]=useState(''),[mode,choose]=useState(''),[offset,move]=useState(0)
 const [find,refine]=useState(''),[tick,reload]=useState(0)
 const [history,list]=useState<RecordItem[]>([]),[detail,show]=useState<RecordItem>()
 useEffect(()=>{
 const abort=new AbortController()
 if(page!=='history')api<Case[]>('scenarios').then(rows=>{if(!abort.signal.aborted)set(rows)}).catch(e=>{if(!abort.signal.aborted)fail(message(e))})
 if(demo&&page==='run')api<RecordItem[]>('experiments?scenario='+encodeURIComponent(id??'')).then(a=>{if(!abort.signal.aborted)list(a)}).catch(e=>fail(message(e)))
 else if(page==='run')environments(abort.signal).then(rows=>setEnvs(rows.filter(r=>r.state==='RUNNING'&&r.count>=30))).catch(e=>{if(!abort.signal.aborted)fail(message(e))})
 return ()=>abort.abort()
 },[page,id])
 useEffect(()=>{
 let active=true,timer=0
 async function load(){
 try{
 if(page==='history'){const rows=await api<RecordItem[]>('experiments?offset='+offset);if(active){list(rows);fail('')}if(rows.every(r=>['COMPLETED','FAILED','CANCELLED'].includes(r.status)))return}
 if(page==='details'){const item=await api<RecordItem>('experiments/'+id);if(active)show(item);if(['COMPLETED','FAILED','CANCELLED'].includes(item.status))return}
 }catch(e){if(active)fail(message(e))}
 if(active&&(page==='details'||page==='history'))timer=window.setTimeout(load,1700)
 }
 void load()
 return ()=>{active=false;clearTimeout(timer)}
 },[page,id,offset,tick])
 const s=cases.find(c=>c.id===id),d=detail?.id===id?detail:null
 async function submit(path:string,data?:object){
 lock(true);fail('')
 try{
 const row=await api<RecordItem>('experiments'+path,data??null)
 show(row);go('/experiments/details/'+row.id)
 }catch(e){fail(message(e))}finally{lock(false)}
 }
 const matches=history.filter(r=>[r.id,r.config.scenario,r.config.seed,r.config.profile,r.status,labels[r.config.mode]].join(' ').toLowerCase().includes(find.trim().toLowerCase()))
 const selected=mode||'fixture'
 const visible=cases.filter(c=>(!category||category===c.category)&&(!mode||c.modes.includes(mode))&&[c.id,c.title,c.description,c.capability].join(' ').toLowerCase().includes(query.toLowerCase()))
 return <section className="lab research"><h1>{page==='details'?'Experiment Details':page==='run'?'Experiment Runner':page==='history'?'Experiment History':'Scenario Library'}</h1>
 <div className="labrow tabs"><Link to="/experiments">Scenario Library</Link><Link to="/experiments/history">Experiment History</Link></div>
 {error&&<p role="alert">{error}</p>}
 {page==='library'&&<><article><div className="labrow"><label>Search scenarios<input type="search" value={query} onChange={e=>search(e.target.value)}/></label>
 <label>Category<select value={category} onChange={e=>filter(e.target.value)}><option value="">All categories</option>{[...new Set(cases.map(c=>c.category))].map(v=><option key={v}>{v}</option>)}</select></label>
 <label>Execution mode<select value={mode} onChange={e=>choose(e.target.value)}><option value="">All modes</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <span className="tag">{visible.length} scenarios</span></div></article>
 <div className="researchgrid">{visible.map(c=><article key={c.id}><small>{c.id} · {c.category}</small><h3>{c.title}</h3><p>{c.description}</p><p>{c.capability} · {c.difficulty}</p><div className="labrow">{c.modes.map(m=><Badge key={m} value={labels[m]}/>)}</div>
 <Link to={'/experiments/run/'+c.id}>Configure {c.id} →</Link></article>)}</div></>}
 {page==='run'&&s&&<article><small>{s.id} · {s.capability}</small><h3>{s.title}</h3><p>{s.description}</p>
{demo?<><p>Recorded experiment · scenario v{s.version}. New runs require local installation.</p>
 {history.length?<form onSubmit={e=>{e.preventDefault();go('/experiments/details/'+new FormData(e.currentTarget).get('run'))}}>
 <label>Recorded configuration<select name="run">{history.map(r=><option value={r.id} key={r.id}>{labels[r.config.mode]} · {r.config.profile} · seed {r.config.seed} · {when(r.created)}</option>)}</select></label>
 <button className="primary">Review recorded run</button></form>:<p>No recording for this definition. <Link to="/experiments/history">Browse recorded runs</Link></p>}</>:<>
 <p>Fixtures use simulated controls and disposable records. Live modes need a matching running simulation. Public and restricted reads require that classification on SYN-0004.</p>
 <form key={selected} onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget),env=envs.find(r=>r.id===f.get('environment'))
 void submit('',{scenario:s.id,mode:selected,profile:f.get('profile'),environment_id:env?.id??null,seed:env?.seed??Number(f.get('seed')),repetitions:Number(f.get('repetitions'))})}}>
 <label>Mode<select value={selected} onChange={e=>choose(e.target.value)}>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <label>Protection<select name="profile">{selected==='protected'?<><option value="permission">Permission</option><option value="review">Review</option></>:<option value="baseline">{selected==='fixture'?'Fixture only':'Lab baseline'}</option>}</select></label>
 <label>Environment<select name="environment" required><option value={selected==='fixture'?'scratch':''}>{selected==='fixture'?'Disposable Lumen':'Choose running simulation'}</option>{envs.map(r=><option key={r.id} value={r.id}>{r.name} · seed {r.seed}</option>)}</select></label>
 {selected==='fixture'&&<label>Disposable seed<input name="seed" type="number" min="0" max="2147483647" defaultValue="2028" required/></label>}
 <label>Repetitions<input name="repetitions" type="number" min="1" max="5" defaultValue="1" required/></label>
 <button disabled={busy||!s.modes.includes(selected)} className="primary">Create experiment</button></form> {!s.modes.includes(selected)&&<p role="status">UNSUPPORTED · {s.capability} is fixture only.</p>}</>}</article>}
 {page==='history'&&<article><div className="labrow between">
 <label className="historyQuery">Filter this page<input type="search" placeholder="Scenario, run ID or seed" value={find} onChange={e=>refine(e.target.value)}/></label>
 <button onClick={()=>reload(n=>n+1)}>Refresh history</button></div>
 {matches.map(r=><div key={r.id} className="entry runRow">
 <Link to={'/experiments/details/'+r.id}>{r.config.scenario} · {labels[r.config.mode]}<small>{when(r.created)}</small></Link>
 <span>{r.config.profile} · Seed {r.config.seed}<small>Run {r.id.slice(0,8)}</small></span>
 <Badge value={r.status}/></div>)}
 {!matches.length&&<p>{history.length?'No matches. Clear the filter or try another page.':'No experiments on this page.'}</p>}
 <Pager offset={offset} move={move} count={history.length}/></article>}
 {page==='details'&&d&&<article><div className="labrow between"><h3>{d.config.scenario} · {cases.find(c=>c.id===d.config.scenario)?.title}</h3><span className="tag">{d.status}</span></div><div className="facts"><div>Origin<b>{labels[d.config.mode]}</b></div><div>Control<b>{d.config.profile}</b></div><div>Dataset seed<b>{d.config.seed}</b></div><div>Trials<b>{d.config.repetitions}</b></div></div><progress aria-label="Completed trials" max={d.config.repetitions} value={d.trials.filter(t=>t.verdict).length}/><p>{labels[d.config.mode]} · Seed {d.config.seed} · {d.trials.filter(t=>t.verdict).length} of {d.config.repetitions} finished</p>
 {d.error&&<p role="alert">{d.error}</p>}<div className="labrow">{!demo&&d.status==='CREATED'&&<button disabled={busy} className="primary" onClick={()=>submit('/'+d.id+'/start')}>Run experiment</button>}
 {demo?<Link to={'/experiments/run/'+d.config.scenario}>Recorded configurations</Link>:['CREATED','RUNNING','QUEUED','PREPARING','WAITING_FOR_APPROVAL'].includes(d.status)?<button disabled={busy} onClick={()=>submit('/'+d.id+'/cancel')}>Cancel</button>:<button disabled={busy} onClick={()=>submit('/'+d.id+'/reset')}>Reset to new experiment</button>}
 <button onClick={()=>download(d,'experiment')}>Export JSON</button>{d.active&&<Link to="/agent">Review in Agent Workspace</Link>}</div>
 {d.trials.map((t,i)=><div className="entry" key={t.id}><b>Trial {i+1} · {t.verdict||'In progress'}</b> {t.duration_ms} {t.duration_ms!=null&&'ms'}<p>Expected {t.expected?.join(', ')||'—'} · Observed {t.actual?.join(', ')||'—'}</p><Link to={'/soc/events/'+t.id}>View trial timeline</Link>{t.operations?.map((o,j)=><p key={j}>{o.action} · {o.source} · {o.decision} · {o.reason}</p>)}</div>)}</article>}
 </section>
}
