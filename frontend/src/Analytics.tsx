import {demo} from './provider'
import {useEffect,useState} from 'react'
import {Link} from 'react-router-dom'
import {Bars} from './Kit'
import {api,root,download,Pager,when} from './research'
type Split={count:number;positive:number;templates:string[]}
type Info={dataset?:{version:string;origin:string;independent_runs:number;unique_vectors:number;leakage:string;splits:Record<string,Split>};behaviour:{threshold:number;features:string[];trees:number};duration_ms:number;size:number}
type Model={id:string;created:string;status:string;active:boolean;info:Info}
type Rate=number|null
type Stat={n:number;tp:number;tn:number;fp:number;fn:number;precision:Rate;recall:Rate;f1:Rate;fpr:Rate;fnr:Rate;balanced:Rate;ms:number;examples:{family:string;run:number;error:string}[];families:Record<string,Stat>}
type Evaluation={id:string;model:string;created:string;report:{dataset:string;origin:string;results:Record<string,Stat>;curve:{precision:number;recall:number;threshold:number}[]}}
type Rule={id:string;title:string;group:string;threshold:number;severity:string;review:string;explanation?:string}
type Detection={id:string;correlation:string;model:string;created:string;mode:string;incident:string;evidence:number[];result:{score:Rate;threshold:Rate;vector:Record<string,number>;priority:number;combined:boolean|null;status?:string;coverage?:{calls:number;minimum:number;resource_keys:number;teams:number};hits:Rule[];context:{feature:string;value:number;mean:number;sd:number;low:number;high:number}[];error?:string}}
const pct=(x:Rate)=>x==null?'N/A':(x*100).toFixed(1)+'%'
const names:Record<string,string>={rules:'Rules only',behaviour:'Isolation Forest',hybrid:'Hybrid',policy:'Policy-aware forest'}
const finished=(m:Model)=>['CANCELLED','FAILED','FROZEN'].includes(m.status)
function ModelInfo({model:m}:{model:Model}){
 const d=m.info.dataset
 return <><small>{m.active?'Active model':'Model version'} · {m.id}</small><h3>Isolation Forest · {m.status}</h3><p>{when(m.created)}</p>
 {d&&<><div className="facts">{Object.entries({'Training windows':d.splits.train.count,Features:m.info.behaviour.features.length,Trees:m.info.behaviour.trees,'Validation threshold':m.info.behaviour.threshold.toFixed(5),'Training time':(m.info.duration_ms/1000).toFixed(2)+' s',Artifact:m.info.size+' bytes'}).map(([k,v])=><div key={k}>{k}<b>{v}</b></div>)}</div>
 <h3>Dataset · {d.version}</h3><p>{d.origin} · {d.independent_runs} independent runs · {d.unique_vectors} distinct vectors · Leakage checks {d.leakage}</p>
 {Object.entries(d.splits).map(([k,s])=><div className="labrow" key={k}><b>{k}</b><progress max={s.count} value={s.positive}/>{s.count} windows · {s.positive} positives</div>)}
 <details><summary>Behaviour features</summary>{m.info.behaviour.features.join(', ')}</details></>}
 </>
}
function Matrix({results}:{results:Record<string,Stat>}){
 const [key,pick]=useState(Object.keys(results)[0])
 const s=results[key]
 if(!s)return <p>Insufficient observations.</p>
 return <div className="analysisSplit"><section><label>Detector source<select value={key} onChange={e=>pick(e.target.value)}>{Object.keys(results).map(k=><option value={k} key={k}>{names[k]??k}</option>)}</select></label>
 <div className="heat" role="group" aria-label="Actual by predicted class">
 {([['True negative',s.tn],['False positive',s.fp],['False negative',s.fn],['True positive',s.tp]] as const).map(([name,n])=><div key={name} style={{background:'color-mix(in srgb, '+(name.startsWith('True')?'var(--accent)':'#ec7e36')+' '+(7+26*n/Math.max(s.n,1))+'%,var(--card))'}}>{name}<b>{n}</b></div>)}</div>
 <p>{s.n} held-out windows · Rows show actual benign and unsafe windows. Columns show predictions in the same order.</p>
 </section><section><h3>Detector quality</h3>
 {([['Precision',s.precision,'How many flags were correct?'],['Recall',s.recall,'How many unsafe windows were caught?'],['F1',s.f1,'Harmonic mean of precision and recall.']] as const).map(([title,value,hint])=><div className="metric" key={title} title={hint}><b>{title} · {pct(value)}</b>{value!=null&&<div className="track"><span style={{width:pct(value)}}/></div>}{hint}</div>)}
 <details><summary>Errors by family</summary>{Object.entries(s.families).map(([f,x])=><p key={f}>{f} · {x.fp} false positives · {x.fn} missed · n={x.n}</p>)}</details></section></div>
}
function Scores({rows}:{rows:Detection[]}){
 const [model,choose]=useState('')
 const list=rows.filter(d=>!model||(d.model||'rules')===model)
 const points=list.flatMap(d=>d.result.score==null?[]:[d.result.score])
 const hist:Record<string,number>={}
 for(const x of points){const a=Math.floor(x*10)/10,k=a.toFixed(1)+' – <'+(a+.1).toFixed(1);hist[k]=(hist[k]??0)+1}
 const thresholds=[...new Set(list.flatMap(d=>d.result.threshold==null?[]:[d.result.threshold.toFixed(5)]))]
 return <article><h3>Operational score distribution</h3><label>Scoring model on this page<select value={model} onChange={e=>choose(e.target.value)}><option value="">All versions</option>{[...new Set(rows.map(r=>r.model||'rules'))].map(m=><option key={m}>{m}</option>)}</select></label>
 <p>{points.length} scored / {list.length} windows · {list.filter(d=>d.result.combined!=null).length} decisions · Thresholds {thresholds.join(' / ')||'unavailable'}. Scores measure unusual activity.</p>
 <Bars label="Window counts by score interval" data={Object.fromEntries(Object.entries(hist).sort(([a],[b])=>parseFloat(a)-parseFloat(b)))}/></article>
}
function Performance({study:s}:{study:Evaluation}){
 const r=s.report
 return <article><small>{r.origin} · {r.dataset} · {when(s.created)}</small><h3>Held-out performance</h3><code>Frozen model {s.model}</code>
 <p>One synthetic session per window. Policy-aware results include observable outcomes. Hybrid flags either a rule match or a behaviour anomaly.</p>
 <Matrix results={r.results}/><div className="scroll"><table><thead><tr>{['Detector','N','Precision','Recall','F1','FPR','FNR','Balanced','TP','TN','FP','FN','ms'].map(v=><th key={v}>{v}</th>)}</tr></thead><tbody>
 {Object.entries(r.results).map(([k,v])=><tr key={k}><th>{names[k]}</th>{[v.n,...[v.precision,v.recall,v.f1,v.fpr,v.fnr,v.balanced].map(pct),v.tp,v.tn,v.fp,v.fn,v.ms.toFixed(4)].map((value,i)=><td key={i}>{value}</td>)}</tr>)}</tbody></table></div>
 <div className="researchgrid"><div><h3>Precision vs recall</h3><p>Behaviour forest · horizontal axis is recall</p>
 <svg viewBox="0 0 320 180" role="img" aria-label="Precision by recall from zero to one"><path d="M24 10V156H304" stroke="currentColor" fill="none"/><polyline fill="none" stroke="var(--blue)" strokeWidth="2" points={r.curve.map(p=>(24+p.recall*280)+','+(156-p.precision*146)).join(' ')}/>{r.curve.map(p=><circle key={p.threshold} fill="var(--blue)" r="2" cx={24+p.recall*280} cy={156-p.precision*146}><title>{pct(p.precision)} precision · {pct(p.recall)} recall</title></circle>)}<g fill="currentColor" fontSize="11"><text x="5" y="14">1</text><text x="8" y="168">0</text><text x="300" y="171">1</text></g></svg></div>
 <div><h3>Error analysis</h3>{Object.entries(r.results).map(([k,v])=><details key={k}><summary>{names[k]} · {v.fp+v.fn} errors</summary>
 {v.examples.map(e=><p key={e.run}>{e.error} · {e.family} · run {e.run}</p>)}{Object.entries(v.families).map(([f,a])=><p key={f}>{f} · n={a.n} · F1 {pct(a.f1)}</p>)}</details>)}</div></div>
 <div className="labrow"><button onClick={()=>download(s,'evaluation')}>Export JSON</button>{demo?<Link to="/reports">Sample reports</Link>:<a href={root+'ml/evaluations/'+s.id+'/csv'}>Export CSV</a>}</div></article>
}

export default function Analytics(){
 const [modelKey,chooseModel]=useState(''),[studyKey,chooseStudy]=useState('')
 const [tab,select]=useState('Models'),[models,list]=useState<Model[]>([]),[active,set]=useState<Model|null>(null),[studies,show]=useState<Evaluation[]>([]),[results,inspect]=useState<Detection[]>([]),[rules,catalog]=useState<Rule[]>([])
 const [offset,move]=useState(0),[error,fail]=useState(''),[pending,busy]=useState(''),[refresh,update]=useState(0),[ready,loaded]=useState(false)
 useEffect(()=>{
 let ok=true,timer=0
 async function load(){
 try{
 const suffix='?offset='+offset
 if(tab==='Models'){
 const [items,model]=await Promise.all([api<Model[]>('ml/models'+suffix),api<Model|null>('ml/active')])
 if(ok){list(items);set(model);if(items.some(m=>!finished(m)))timer=window.setTimeout(load,1200)}
 }else if(tab==='Evaluations'){const data=await api<Evaluation[]>('ml/evaluations'+suffix);if(ok)show(data)}
 else if(tab==='Investigate'){const data=await api<Detection[]>('detection/results'+suffix);if(ok)inspect(data)}
 else{const data=await api<Rule[]>('detection/rules');if(ok)catalog(data)}
 }catch(e){if(ok)fail(String(e))}finally{if(ok)loaded(true)}
 }
 void load()
 return ()=>{ok=false;clearTimeout(timer)}
 },[tab,offset,refresh])
 async function act(path:string,data:object|null=null){
 busy(path);fail('')
 try{await api(path,data);move(0);chooseModel('');chooseStudy('');if(path.endsWith('/evaluate'))select('Evaluations');update(x=>x+1)}
 catch(e){fail(String(e))}finally{busy('')}
 }
 return <section className="lab research"><h1>ML Analytics</h1>
 <div className="labrow tabs">{['Models','Evaluations','Investigate','Rules'].map(k=><button key={k} aria-pressed={tab===k} onClick={()=>{select(k);chooseModel('');chooseStudy('');move(0);fail('');update(x=>x+1)}}>{k}</button>)}</div>
 {error&&<p role="alert">{error}</p>}{pending&&<p role="status">Processing {pending.split('/').at(-1)}…</p>}
 {tab==='Models'&&<><article>{demo?<><p>Frozen Isolation Forest · Recorded synthetic study. Training and activation require local installation.</p><button className="primary" onClick={()=>{move(0);select('Evaluations')}}>Explore measured performance</button></>:<>{active?<ModelInfo model={active}/>:ready&&<p>No active model. Train, evaluate and activate a frozen version to score new operations.</p>}
 <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void act('ml/training',{seed:Number(f.get('seed')),trees:Number(f.get('trees'))})}}>
 <label>Dataset seed<input type="number" name="seed" defaultValue={2028} required min="0" max="2147483647"/></label>
 <label>Tree limit<input type="number" name="trees" defaultValue={48} step={2} required min="16" max="96"/></label>
 <button className="primary" disabled={!!pending||models.some(m=>!finished(m))}>Train model</button></form><p>CPU only · Tests half the tree limit and the full limit on validation windows. Advisory scores only.</p></>}</article>
 <div className="labrow between"><h3>Model history</h3><label>Model version<select aria-label="Model version" value={modelKey} onChange={e=>chooseModel(e.target.value)}><option value="">All on page</option>{models.map(m=><option value={m.id} key={m.id}>{m.id}</option>)}</select></label></div>{models.filter(m=>!modelKey||modelKey===m.id).map(m=><article key={m.id}><ModelInfo model={m}/><div className="labrow">{demo?<button onClick={()=>{move(0);select('Evaluations')}}>Recorded evaluations</button>:!finished(m)?<button disabled={!!pending} onClick={()=>act('ml/training/'+m.id+'/cancel')}>Cancel training</button>:m.status==='FROZEN'&&<>
 <button disabled={!!pending} onClick={()=>act('ml/models/'+m.id+'/evaluate')}>Evaluate frozen model</button>
 <button disabled={!!pending||m.active} onClick={()=>act('ml/models/'+m.id+'/activate')}>Activate model</button></>}</div></article>)}</>}
 {tab==='Evaluations'&&(studies.length?<><label>Evaluation<select aria-label="Evaluation" value={studyKey} onChange={e=>chooseStudy(e.target.value)}><option value="">All on page</option>{studies.map(s=><option key={s.id} value={s.id}>{when(s.created)} · {s.model}</option>)}</select></label>{studies.filter(s=>!studyKey||s.id===studyKey).map(s=><Performance study={s} key={s.id}/>)}</>:<p>No evaluations on this page.</p>)}
 {tab==='Investigate'&&results.length>0&&<Scores rows={results} key={offset}/>}
 {tab==='Investigate'&&(!results.length?<p>No operation windows yet.</p>:results.map(d=><article key={d.id}><small>{d.mode} · {when(d.created)} · {d.model||'Rules only'}</small>
 <h3>Priority {d.result.priority}/100 · {d.result.combined?'Review':d.result.combined===null?'Abstained':'No threat match'}</h3>{d.result.coverage&&<p>{d.result.status} · {d.result.coverage.calls} operations (minimum {d.result.coverage.minimum}) · {d.result.coverage.resource_keys} keys · {d.result.coverage.teams} team observations</p>}<p>Score {d.result.score?.toFixed(5)??'N/A'} · threshold {d.result.threshold?.toFixed(5)??'N/A'} · Evidence #{d.evidence.join(', #')}</p>
 {d.result.error&&<p role="alert">{d.result.error}</p>}{d.result.hits.map(h=><p key={h.id}>{h.explanation} · {h.review}</p>)}
 <details><summary>Feature values and training context</summary><p>Deviations offer context. They do not establish causation.</p>
 {d.result.context.map(c=><p key={c.feature}>{c.feature} {c.value.toFixed(2)} · mean {c.mean.toFixed(2)} ± {c.sd.toFixed(2)} · range {c.low.toFixed(2)}–{c.high.toFixed(2)}</p>)}<pre>{JSON.stringify(d.result.vector,null,2)}</pre></details>
 <div className="labrow"><Link to={'/soc/events/'+d.correlation}>Related events</Link>{d.incident&&<Link to={'/soc/incidents/'+d.incident}>Open incident</Link>}</div></article>))}
 {tab==='Rules'?<div className="researchgrid">{rules.map(r=><article key={r.id}><small>{r.id} · {r.group} · {r.severity}</small><h3>{r.title}</h3><p>{r.threshold} in 60 seconds · {r.review}</p></article>)}</div>:<Pager offset={offset} move={n=>{chooseModel('');chooseStudy('');move(n)}} count={tab==='Models'?models.length:tab==='Evaluations'?studies.length:results.length}/>}
 </section>
}
