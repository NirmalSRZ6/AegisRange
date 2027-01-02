import {demo} from './provider'
import {useEffect,useState} from 'react'
import {Link,useNavigate,useParams} from 'react-router-dom'
import {download,api,root,when,Pager} from './research'
import type {Card} from './Forensics'

type Claim={ref:string;field:string;value:string;id:string;record:string;source:string;utc:string;kind:string}
type Message={id:string;collection:string;created:string;ended:string;model:string;status:string;question:string;error:string|null;duration_ms:number;answer:{claims:Claim[];interpretation:string;recommendation:string;scope:number;insufficient:boolean;limitations:string;rationale?:string;guide?:string[];origin?:string;application_guide?:string[]}}
type Service={service:string;model:string;available:boolean}
type Incident={id:string;title:string;created:string}
const suggestions=['Summarize the operation action and outcome.','Which synthetic keys were involved?','What was the final policy decision?','What approval reason was recorded?','Which detector generated an alert?','Which defensive review is supported by the decision?']
function Finding({message:m}:{message:Message}){
 const a=m.answer
 const link=root+'investigator/'+m.id+'/export/'
 return <article><small>{demo?'RECORDED AI':'LOCAL AI'} · {m.model} · {(m.duration_ms/1000).toFixed(2)} s</small>
 <h3>{m.question}</h3>
 <p>{a.scope} records supplied · Exact matches checked at answer time. Check that each record answers the question. Other evidence may have been omitted.</p>
 <div className="analysisSplit"><section>{a.insufficient?<p role="status">Insufficient evidence in the selected records.</p>:<>
 <h4>Observed facts · {a.origin==='application'?'selected by application':'selected by model'}</h4>
 <p>Times are UTC. Equal timestamps do not establish real-time order.</p>
 {a.claims.map((f,i)=><div key={i} className="entry timeline">
 <small>{f.utc} · {f.source} / {f.kind}</small>
 <strong>{f.field} · {f.value}</strong>
 <code>{f.ref} · Evidence {f.id}</code><code>Source record {f.record}</code>
 <Link to={'/forensics/'+m.collection+'?item='+f.id}>Open evidence {f.ref}</Link>
 </div>)}</>}
 </section><section><small>Experimental AI review · No actions taken</small>
 <h4>Possible interpretation · unverified</h4><p>{a.interpretation==='none'?'No interpretation offered.':a.interpretation}</p>
 <h4>Model recommendation</h4><p>{a.recommendation==='none'?'No review suggested by the model.':a.recommendation+' · For human review only.'}</p>
 {a.rationale&&<><h4>Application rationale</h4><p>{a.rationale}</p></>}{Boolean(a.guide?.length)&&<><h4>Application guidance</h4>{a.guide?.map(line=><p key={line}>{line}</p>)}</>}<p>{a.limitations}</p></section></div>
{demo?<div className="labrow"><Link to="/reports">Sample investigation PDF</Link><button onClick={()=>download(m,'finding')}>Findings JSON</button></div>:<> <div className="labrow"><a href={link+'pdf'}>Forensic PDF with AI findings</a><a href={link+'json'}>Findings JSON</a></div></>}</article>
}
function Chat({id}:{id:string}){
 const [card,select]=useState<Card>(),[service,status]=useState<Service>(),[history,list]=useState<Message[]>([]),[last,success]=useState<Message|null>(null),[question,edit]=useState(''),[error,fail]=useState(''),[page,move]=useState(0),[tick,refresh]=useState(0),[busy,lock]=useState(false)
 const active=history.find(m=>m.status==='RUNNING')
 useEffect(()=>{
 let ok=true,timer=0
 async function load(){
 try{
 const [c,s]=await Promise.all([api<Card>('evidence/'+id+'/view',null),demo?undefined:api<Service>('agent/status')])
 if(ok){select(c);status(s)}
 }catch(e){if(ok)fail(String(e))}
 }
 async function poll(){
 try{
 const [h,l]=await Promise.all([api<Message[]>('investigator?collection='+id+'&offset='+page),demo?null:api<Message|null>('investigator/latest/'+id)])
 if(ok){list(h);success(l);if(h.some(m=>m.status==='RUNNING'))timer=window.setTimeout(poll,850)}
 }catch(e){if(ok)fail(String(e))}
 }
 void load();void poll()
 return ()=>{ok=false;clearTimeout(timer)}
 },[id,tick,page])
 async function send(){
 lock(true);fail('')
 try{
 const m=active?await api<Message>('investigator/'+active.id+'/cancel',null):await api<Message>('investigator',{collection:id,question:question.trim()})
 list([m,...history.filter(x=>x.id!==m.id)]);move(0);if(!active)edit('')
 }catch(e){fail(String(e))}finally{lock(false);refresh(n=>n+1)}
 }
 return <>
 <div className="researchgrid">
 <article><small>INVESTIGATION SCOPE</small><h3>{card?.mode} · {card?.integrity??'Checking collection'}</h3>
 <code>{id}</code><p>Incident {card?.incident??'N/A'}<br/>Experiment {card?.experiment??'N/A'}</p>
 <Link to={'/forensics/'+id}>Open evidence details</Link></article>
{demo?<article><small>Recorded AI session</small><h3>{history[0]?.model??'Research archive'}</h3><p>Review prior responses. New questions require local installation.</p></article>:<> <article><small>LOCAL OLLAMA</small><h3>{service?.model??'Checking model'}</h3>
 <p role="status">{service?.service} {service&&!service.available?'· Model unavailable':''} · {active?'Validating local inference…':'Idle'}</p>
 <p>Last successful response · {last?when(last.ended):'None'}</p>
 <button onClick={()=>{fail('');refresh(x=>x+1)}}>Refresh connection</button></article></>}</div>
 {error&&<p role="alert">{error}</p>}
 {demo?<article><h3>Recorded questions</h3><div className="labrow">{history.map(m=><button key={m.id} aria-pressed={question===m.id} onClick={()=>edit(question===m.id?'':m.id)}>{m.question}</button>)}</div>{question&&<button onClick={()=>edit('')}>Show full history</button>}{!history.length&&<p>No recorded conversation for this collection. <Link to="/investigator">Choose another collection</Link></p>}</article>:<> <article><h3>Ask about this collection</h3>
 <p>Each question uses only selected evidence from this collection. Questions are stored locally. Use synthetic details only.</p>
 <div className="labrow">{suggestions.map(s=><button key={s} onClick={()=>edit(s)}>{s}</button>)}</div>
 <form className="suite" onSubmit={e=>{e.preventDefault();if(!active)void send()}}>
 <label>Question<input required minLength={4} maxLength={320} placeholder="Ask about an observation or decision" value={question} onChange={e=>edit(e.target.value)}/></label>
 {active?<button type="button" disabled={busy} onClick={()=>void send()}>Cancel inference</button>:<button className="primary" disabled={busy||!service?.available||card?.integrity!=='VERIFIED'||question.trim().length<4}>Ask local model</button>}</form>
 {card&&card.integrity!=='VERIFIED'&&<p>Verify the complete collection in Forensics Center first.</p>}</article></>}
 <h3>Conversation history</h3>
 {history.filter(m=>!demo||!question||m.id===question).map(m=>m.status==='COMPLETED'?<Finding key={m.id} message={m}/>:<article key={m.id}>{m.question}<p>{m.status} · {m.error??(demo?'No validated answer':'Waiting for validated output')}</p>{m.answer?.application_guide?.map(line=><p key={line}>Application guidance · {line}</p>)}</article>)}
 {!active&&<Pager offset={page} move={move} count={history.length}/>}</>
}
export default function Investigator(){
 const {id}=useParams(),go=useNavigate()
 const [cases,incidents]=useState<Incident[]>([]),[cards,list]=useState<Card[]>([]),[filter,choose]=useState(''),[offset,move]=useState(0),[page,turn]=useState(0),[error,fail]=useState('')
 useEffect(()=>{
 if(id)return
 let ok=true
 Promise.all([api<Incident[]>('soc/incidents?offset='+page),api<Card[]>('evidence?offset='+offset+(demo?'&recorded=1':'')+(filter?'&incident='+filter:''))]).then(([a,b])=>{if(ok){incidents(a);list(b)}}).catch(e=>{if(ok)fail(String(e))})
 return ()=>{ok=false}
 },[id,offset,page,filter])
 return <section className="research lab"><h1>AI Investigator</h1>
 <div className="tabs labrow"><Link to="/investigator">Select collection</Link><Link to="/forensics">{demo?'Review evidence':'Collect evidence'}</Link></div>
 {id&&/^[a-f0-9-]{36}$/.test(id)?<Chat key={id} id={id}/>:<>
 {error&&<p role="alert">{error}</p>}
 <article><h3>Investigation scope</h3><label>Incident filter<select value={filter} onChange={e=>{choose(e.target.value);move(0);list([])}}><option value="">All collections</option>{cases.map(c=><option key={c.id} value={c.id}>{c.title} · {when(c.created)} · {c.id.slice(0,8)}</option>)}</select></label>
 <Pager offset={page} move={n=>{choose('');turn(n);move(0)}} count={cases.length}/></article>
 <article><h3>Evidence collections</h3>{!cards.length&&<p>No collections on this page. Preserve and verify evidence in Forensics Center.</p>}
 {cards.map(c=><button key={c.id} className="choice" onClick={()=>go('/investigator/'+c.id)}>{c.mode} · {when(c.created)} · {c.integrity}{demo?' · '+c.questions+' recorded questions':''}<span>{c.id}</span></button>)}
 <Pager offset={offset} move={move} count={cards.length}/></article></>}
 </section>
}
