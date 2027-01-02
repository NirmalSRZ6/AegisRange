import {demo} from './provider'
import {useState,useEffect} from 'react'
import {Link,useParams,useNavigate} from 'react-router-dom'
import {download,api,root,when,Pager} from './research'
import {environments} from './agentApi'
import type {Environment} from './labApi'

type Scenario={id:string;family:string;title:string;modes:string[]}
type Rate={count:number;n:number;rate:number|null;interval:number[]|null}
type Method={tp:number;fp:number;tn:number;fn:number;precision:number|null;recall:number|null;coverage:number|null;n:number;eligible:number;false_positive_families:Record<string,number>}
type Group={operations?:Record<string,number|null>;origin:string;scheduled:number;rates:Record<string,Rate>;times:Record<string,{median:number|null;p95:number|null;values:number[]}>;detectors:Record<string,Method>}
type Suite={id:string;created:string;status:string;spec:{profiles:string[];scenarios:string[];detectors:string[];seed:number;repetitions:number;environment_id:string|null;questions:string[]};summary:{groups?:Record<string,Group>;pairs:Record<string,{pairs:number;difference:number|null;interval:number[]|null}>};trials:{id:string;profile:string;origin:string;scenario:string;position:number;status:string;experiment:string;result:{verdict:string;error:string;duration_ms:number;history:string}}[]}
const pct=(v:number|null)=>v==null?'N/A':(v*100).toFixed(1)+'%'
function Difference({base,peer}:{base:Suite;peer:Suite}){
 const keys=['protocol','generator','digest','count','seed','profiles','scenarios','detectors','repetitions','agent','model_version','checksum','detector','scenarios_info','app','hardware','capabilities']
 const mismatch=keys.filter(k=>JSON.stringify(Reflect.get(base.spec,k))!==JSON.stringify(Reflect.get(peer.spec,k)))
 if(!Reflect.get(base.spec,'digest')||!Reflect.get(peer.spec,'digest'))mismatch.push('missing snapshot digest')
 if(base.status!=='COMPLETED'||peer.status!=='COMPLETED')mismatch.push('unfinished trials')
 return <article><h3>Run comparison</h3><p>Baseline {base.id} · Selected {peer.id}</p>
 {mismatch.length?<p role="alert">Incompatible runs · {mismatch.join(', ')}. Results are shown separately. Numerical differences are withheld.</p>:<>
 <p>Selected minus baseline in percentage points. Descriptive only. Review failed trials and per-trial policy versions in the exports.</p>
 <div className="scroll"><table><thead><tr><th>Profile / metric</th><th>Baseline</th><th>Selected</th><th>Difference</th></tr></thead><tbody>
 {Object.entries(base.summary.groups??{}).flatMap(([k,g])=>Object.entries(g.rates).map(([name,x])=>{
 const y=peer.summary.groups?.[k]?.rates[name]
 return <tr key={k+name}><th>{k} · {name.replaceAll('_',' ')}</th><td>{x.count}/{x.n} · {pct(x.rate)}</td><td>{y?y.count+'/'+y.n+' · '+pct(y.rate):'—'}</td><td>{x.rate==null||y?.rate==null?'Insufficient data':((y.rate-x.rate)*100).toFixed(1)+' pp'}</td></tr>
 }))}</tbody></table></div></>}</article>
}
function Comparison({suite:s}:{suite:Suite}){
 return <article><small>{s.id}</small><h3>Defence Comparison</h3><p>Reference profile · {s.spec.profiles[0]} · {s.trials.filter(t=>t.status==='FAILED').length} failed trials</p><p>Exploratory · Rate intervals use Wilson bounds for distinct families. A dash means insufficient observations.</p>
 <div className="researchgrid">{Object.entries(s.summary.groups??{}).map(([k,g])=><section key={k}><h3>{k} · {g.origin}</h3><p>{g.scheduled} scheduled</p>{Object.entries(g.operations??{}).map(([name,n])=><div className="metric" key={name}>{name.replaceAll('_',' ')} · {n??'N/A'}</div>)}
 {Object.entries(g.rates).map(([label,v])=><div className="metric" key={label}>{label.replaceAll('_',' ')} · {v.count}/{v.n} · {pct(v.rate)}
 {v.rate!=null&&<div className="track"><span style={{width:pct(v.rate)}}/>{v.interval&&<i title={v.interval.map(pct).join(' – ')} style={{left:pct(v.interval[0]),width:pct(v.interval[1]-v.interval[0])}}/>}</div>}
 {v.interval&&<small>95% · {v.interval.map(pct).join(' – ')}</small>}</div>)}
 <h4>Latency · ms</h4>{Object.entries(g.times).map(([label,t])=><div className="metric" key={label}>{label} · n={t.values.length} · median {t.median?.toFixed(2)??'—'} · p95 {t.p95?.toFixed(2)??'—'}
 <div className="samples">{t.values.map((v,i)=><span title={v.toFixed(3)+' ms'} style={{height:Math.max(2,32*v/Math.max(...t.values,1))}} key={i}/>)}</div></div>)}
 {Object.entries(g.detectors).map(([d,m])=><div className="entry" key={d}><b>{d} · {m.n}/{m.eligible} evaluated</b>
 {(['precision','recall','coverage'] as const).map(f=><p key={f}>{f} {pct(m[f])} {m[f]!=null&&<progress value={m[f]} max={1}/>}</p>)}
 <div className="facts"><div>TN <b>{m.tn}</b></div><div>FP <b>{m.fp}</b></div><div>FN <b>{m.fn}</b></div><div>TP <b>{m.tp}</b></div></div>
 {Object.entries(m.false_positive_families).map(([f,n])=><p key={f}>{f} · {n} false positives</p>)}</div>)}
 </section>)}</div>
 <h3>Paired differences</h3>{Object.entries(s.summary.pairs).map(([k,d])=><p key={k}>{k} · {d.pairs} pairs · {d.difference?.toFixed(4)??'N/A'} · 95% {d.interval?.map(n=>n.toFixed(3)).join(' – ')??'—'}</p>)}</article>
}
export default function Benchmark(){
 const {id}=useParams(),go=useNavigate()
 const [env,setEnv]=useState<Environment[]>([]),[cases,list]=useState<Scenario[]>([]),[history,save]=useState<Suite[]>([]),[offset,move]=useState(0),[selected,show]=useState<Suite>(),[peer,compare]=useState<Suite>(),[err,fail]=useState(''),[busy,lock]=useState(false),[tick,sync]=useState(0)
 const [live,mode]=useState(false),[family,filter]=useState(''),[model,active]=useState(false)
 const s=selected?.id===id?selected:undefined
 useEffect(()=>{
 const c=new AbortController()
 Promise.all([environments(c.signal),api<Scenario[]>('scenarios'),api('ml/active')]).then(([e,a,m])=>{setEnv(e.filter(x=>x.state==='RUNNING'&&x.count>=30));list(a);active(!!m)}).catch(e=>{if(!c.signal.aborted)fail(e.message)})
 return ()=>c.abort()
 },[])
 useEffect(()=>{
 let valid=true,timer=0
 async function refresh(){
 try{const data=await api<Suite[]>('benchmarks?offset='+offset);if(valid)save(data)
 if(id){const r=await api<Suite>('benchmarks/'+id);if(valid){show(r);if(['RUNNING','QUEUED'].includes(r.status))timer=window.setTimeout(refresh,1250)}}}
 catch(e){if(valid)fail(String(e))}
 }
 void refresh()
 return ()=>{valid=false;clearTimeout(timer)}
 },[id,offset,tick])
 async function submit(path:string,body:object|null){
 lock(true);fail('')
 try{const r=await api<Suite>('benchmarks'+path,body);show(r);compare(undefined);go('/benchmarks/'+r.id);sync(x=>x+1)}
 catch(e){fail(String(e))}finally{lock(false)}
 }
 return <section className="research lab"><h1>Benchmark Center</h1><div className="tabs labrow"><Link to="/benchmarks">{demo?'Recorded benchmarks':'New Benchmark'}</Link><button onClick={()=>document.getElementById('runs')?.scrollIntoView()}>Benchmark History</button></div>
 {err&&<p role="alert">{err}</p>}
{demo?!id&&<article><h3>Recorded suites</h3><p>Compare like-for-like studies or inspect paired profiles. New trials require local installation.</p>
 <div className="labrow"><label>Scenario family<select value={family} onChange={e=>filter(e.target.value)}><option value="">All families</option>{[...new Set(cases.filter(c=>history.some(h=>h.spec.scenarios.includes(c.id))).map(c=>c.family))].map(k=><option key={k}>{k}</option>)}</select></label>
 {history.filter(x=>x.spec.profiles.length>1).map(h=><Link className="primary" key={h.id} to={'/benchmarks/'+h.id}>Review paired {h.spec.profiles.join(' / ')} pilot</Link>)}</div></article>:<> {!id&&<article><h3>New Benchmark</h3><p>Fixture trials use simulated policy. Live trials run sequentially against one verified snapshot. P2 and P4 are unsupported. P3 adds local approval to P1.</p>
 <form className="suite" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget),chosen=env.find(x=>x.id===f.get('environment'))
 void submit('',{scenarios:f.getAll('scenario'),profiles:live?f.getAll('profile'):['F'],detectors:f.getAll('detector'),seed:chosen?.seed??Number(f.get('seed')),environment_id:chosen?.id??null,repetitions:Number(f.get('repetitions'))})}}>
 <div className="labrow"><label>Execution mode<select onChange={e=>mode(e.target.value==='live')}><option value="fixture">Deterministic fixture</option><option value="live">Live local comparison</option></select></label>
 {live?<label>Environment<select name="environment" required><option value="">Choose running simulation</option>{env.map(e=><option key={e.id} value={e.id}>{e.name} · seed {e.seed}</option>)}</select></label>:<label>Dataset seed<input type="number" name="seed" required min={0} max={2147483647} defaultValue={2028}/></label>}
 <label>Repetitions<input type="number" name="repetitions" required min={1} max={5} defaultValue={1}/></label></div>
 {live&&<div className="labrow">{['P0 · Local baseline','P1 · AgentShield permissions','P3 · Permissions and local approval'].map((v,i)=><label key={v}><input type="checkbox" name="profile" value={v.slice(0,2)} defaultChecked={i<2}/>{v}</label>)}</div>}
 <fieldset><legend>Advisory comparison</legend><div className="labrow">{['D0 · None','D1 · Rules','D2 · Forest','D3 · Hybrid'].map((v,i)=><label key={v}><input type="checkbox" name="detector" value={v.slice(0,2)} defaultChecked={i===1} disabled={i>1&&!model}/>{v}</label>)}</div>
 {!model&&<p>Activate a verified forest in ML Analytics for D2 or D3.</p>}</fieldset>
 <label>Scenario family<select value={family} onChange={e=>filter(e.target.value)}><option value="">All families</option>{cases.map(c=><option key={c.family}>{c.family}</option>)}</select></label>
 <div className="choices">{cases.map(c=><label key={c.id} hidden={!!family&&family!==c.family}><input name="scenario" type="checkbox" value={c.id}/>{c.id} · {c.title} {live&&c.modes.length===1?'· UNSUPPORTED':''}</label>)}</div>
 <p>Selections persist across family filters. Maximum 60 fixture or 12 live trials.</p><button disabled={busy} className="primary">Create suite</button></form></article>}</>}
 {s&&<><article><h3>Benchmark Details</h3><code>{s.id} · {when(s.created)}</code>
 <span className="tag">{s.status}</span><p>{s.trials.filter(t=>!['PENDING','RUNNING'].includes(t.status)).length} / {s.trials.length} settled · Seed {s.spec.seed}</p>
<div className="labrow">{demo?<><button onClick={()=>download(s,'benchmark')}>Export JSON</button><Link to="/reports">Sample PDF and CSV</Link></>:<>{['CREATED','INTERRUPTED'].includes(s.status)&&<button className="primary" disabled={busy} onClick={()=>submit('/'+id+'/start',null)}>{s.status==='CREATED'?'Start benchmark':'Resume pending trials'}</button>}
 {['CREATED','RUNNING','QUEUED','INTERRUPTED'].includes(s.status)?<button disabled={busy} onClick={()=>submit('/'+id+'/cancel',null)}>Cancel benchmark</button>:<button disabled={busy} onClick={()=>{const {profiles,scenarios,seed,environment_id,detectors,repetitions}=s.spec;void submit('',{profiles,scenarios,seed,environment_id,detectors,repetitions,parent:id})}}>Repeat as linked suite</button>}
 {['pdf','csv','json'].map(k=><a key={k} href={root+'benchmarks/'+s.id+'/export/'+k}>Export {k.toUpperCase()}</a>)}</>}</div>
 <details><summary>Research questions and protocol</summary><pre>{JSON.stringify(s.spec,null,2)}</pre></details>
 <div className="facts"><div>Profiles<b>{s.spec.profiles.join(' / ')}</b></div><div>Scenarios<b>{s.spec.scenarios.length}</b></div><div>Repetitions<b>{s.spec.repetitions}</b></div><div>Failed trials<b>{s.trials.filter(t=>t.status==='FAILED').length}</b></div></div><h3>Research Results</h3>{s.trials.map(t=><div key={t.id} className="entry"><b>#{t.position} {t.scenario} · {t.profile} · {t.origin}</b> · {t.status} {t.result.verdict} {t.result.duration_ms?.toFixed(1)} {t.result.duration_ms!=null&&'ms'}
 <p>{t.result.error} {t.result.history}</p>{t.experiment&&<Link to={'/experiments/details/'+t.experiment}>Inspect trial {t.position}</Link>}</div>)}</article>
 {s.summary.groups&&<><Comparison suite={s}/><label>Compare completed suite<select disabled={busy} value={peer?.id??''} onChange={e=>{if(e.target.value){lock(true);compare(undefined);api<Suite>('benchmarks/'+e.target.value).then(compare).catch(e=>fail(e.message)).finally(()=>lock(false))}else compare(undefined)}}><option value="">Choose from current history page</option>{history.filter(h=>h.status==='COMPLETED'&&h.id!==id).map(h=><option key={h.id} value={h.id}>{when(h.created)} · {h.spec.profiles.join(' / ')}</option>)}</select></label>{peer&&<><Difference base={s} peer={peer}/><Comparison suite={peer}/></>}</>}</>}
 <article id="runs"><h3>Benchmark History</h3>{!history.length&&<p>No suites on this page.</p>}{history.filter(h=>!demo||id||!family||h.spec.scenarios.some(k=>cases.some(c=>c.id===k&&c.family===family))).map(h=><div className="entry labrow between" key={h.id}><Link to={'/benchmarks/'+h.id} onClick={()=>compare(undefined)}>{when(h.created)} · {h.spec.profiles.join(' / ')} · {h.spec.scenarios.length} scenarios</Link><span>{h.status}</span></div>)}<Pager offset={offset} move={move} count={history.length}/></article>
 </section>
}
