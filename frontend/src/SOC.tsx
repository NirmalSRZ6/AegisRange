import {demo} from './provider'
import {useState,useEffect,useRef} from 'react'
import {Badge,Grid,Modal,CopyValue,Bars} from './Kit'
import {Link,useParams,useSearchParams} from 'react-router-dom'
import {root,api,Pager,when} from './research'
export type EventRow={cursor:number;uid:string;category:string;correlation:string;agent?:string;experiment?:string;simulation?:string;source:string;action:string;occurred:string;outcome:string;mode:string;extra:{key?:string;level?:string;decision?:string;ref?:string}}
export type Item={id:string;title:string;correlation:string;mode:string;status:string;severity:string;detector:string;created:string;incident:string;experiment:string;evidence:number[];disposition:string;alerts:Item[];notes:{text:string;status:string;created:string}[]}
type Summary={recent:Item[];sources:Record<string,number>;severity:Record<string,number>;total:number;active:number;alerts:number;incidents:number;denied:number;pending:number;detections:number;volume:Record<string,number>}
const pages:Record<string,string>={overview:'SOC Overview',events:'Live Event Stream',alerts:'Alert Center',incidents:'Incident Workspace'}
const next:Record<string,string>={NEW:'ACKNOWLEDGED',OPEN:'INVESTIGATING',ACKNOWLEDGED:'INVESTIGATING',INVESTIGATING:'RESOLVED',RESOLVED:'CLOSED'}

function useStream(paused:boolean){
 const [state,status]=useState('Connecting'),[last,set]=useState<EventRow>(),[gap,missed]=useState(false)
 useEffect(()=>{
 if(paused)return
 let active=true,after=0,retry=0,ws:WebSocket|undefined,heartbeat=0
 const receive=(items:EventRow[])=>{
 const latest=items.at(-1)
 if(active&&latest&&latest.cursor>after){after=latest.cursor;set(latest)}
 }
 async function connect(){
 if(!active)return
 if(!after){try{const first=await api<EventRow[]>('events');receive(first.slice(0,1))}catch{if(active)status('Backend disconnected')}}
 if(!active)return
 ws=new WebSocket(root.replace(/^http/,'ws')+'events/live?after='+after)
 ws.onmessage=m=>{
 const packet=JSON.parse(m.data)
 if(!active)return
 status('Connected');receive(packet.events)
 if(packet.gap)missed(true)
 clearTimeout(heartbeat);heartbeat=window.setTimeout(()=>{status('Stale');ws?.close()},12500)
 }
 ws.onclose=async()=>{
 clearTimeout(heartbeat)
 if(!active)return
 status('Disconnected · retrying')
 try{const rows=await api<EventRow[]>('events?after='+after);if(active){receive(rows);status('Polling · reconnecting')}}catch{if(active)status('Backend disconnected · stale')}
 if(active)retry=window.setTimeout(connect,2500)
 }
 }
 void connect()
 return ()=>{active=false;clearTimeout(heartbeat);clearTimeout(retry);ws?.close()}
 },[paused])
 return {last,state:paused?'Paused':state,gap}
}

export function Timeline({correlation='',refresh}:{correlation?:string;refresh:string}){
 const form=useRef<HTMLFormElement>(null)
 const [search]=useSearchParams()
 const [rows,set]=useState<EventRow[]>([]),[params,filter]=useState(()=>!correlation&&search.has('since')&&search.has('until')?new URLSearchParams({since:search.get('since')!,until:search.get('until')!,...(search.has('mode')?{mode:search.get('mode')!}:{})}).toString():''),[offset,move]=useState(0),[error,fail]=useState(''),[focus,select]=useState<EventRow>()
 useEffect(()=>{
 let active=true
 const query=new URLSearchParams(params)
 query.set('offset',String(offset))
 if(correlation){query.set('correlation',correlation);query.set('timeline','true')}
 api<EventRow[]>('events?'+query).then(data=>{if(active){set(data);fail('')}}).catch(e=>{if(active)fail(e.message)})
 return ()=>{active=false}
 },[params,offset,correlation,refresh])
 return <article><h3>{correlation?'Incident Timeline':'Stored activity'}</h3>
 {params&&<p>Applied · {decodeURIComponent(params)} <button onClick={()=>{form.current?.reset();move(0);fail('');filter('')}}>Clear filters</button></p>}
 <form ref={form} onSubmit={e=>{e.preventDefault();const data=new FormData(e.currentTarget),q=new URLSearchParams()
 data.forEach((v,k)=>{if(v)q.set(k,['since','until'].includes(k)?new Date(String(v)).toISOString():String(v))})
 move(0);filter(q.toString())}}>
 <label>Search events<input name="q" type="search"/></label><details className="moreFilters"><summary>More filters</summary><div>{Object.entries({category:'Category',source:'Source',outcome:'Outcome',simulation:'Environment ID',experiment:'Experiment ID',since:'From (local time)',until:'Until (local time)'}).map(([k,v])=><label key={k}>{v}<input name={k} type={['since','until'].includes(k)?'datetime-local':'search'}/></label>)}
 <label>Execution source<select name="mode"><option value="">All</option>{['fixture','local','protected','system'].map(m=><option key={m}>{m}</option>)}</select></label></div></details><button>Apply filters</button></form>
 {error&&<p role="alert">{error}</p>}
 {!rows.length&&<p>No matching events.</p>}
 <Grid name="stored events" rows={rows} identity={r=>r.uid} cols={[
 {name:'Event',value:r=>r.cursor},{name:'Recorded',value:r=>r.occurred,cell:r=>when(r.occurred)},{name:'Source',value:r=>r.mode+' · '+r.source},{name:'Category',value:r=>r.category},{name:'Activity',value:r=>[r.action,r.extra.key,r.extra.decision].filter(Boolean).join(' ')},{name:'Outcome',value:r=>r.outcome,cell:r=><Badge value={r.outcome}/>}
 ]} action={r=><button onClick={()=>select(r)}>Inspect #{r.cursor}</button>}/>
 <Pager offset={offset} move={move} count={rows.length} size={50}/>
 {focus&&<Modal side title={'Evidence #'+focus.cursor} close={()=>select(undefined)}><CopyValue value={focus.uid}/>
 <Link to={'/soc/events/'+focus.correlation} onClick={()=>select(undefined)}>Follow correlation</Link>
 {demo&&focus.agent&&<Link to={'/protection?run='+focus.agent}>Review policy decisions</Link>}{focus.experiment&&<p><Link to={'/experiments/details/'+focus.experiment}>Experiment details</Link></p>}
 {['alert','incident'].includes(focus.category)&&<p><Link to={'/soc/'+focus.category+'s/'+focus.extra.ref}>Open {focus.category}</Link></p>}
 <pre>{JSON.stringify(focus,null,2)}</pre></Modal>}</article>
}

function Cases({kind,id,refresh}:{kind:string;id?:string;refresh:string}){
 const [rows,list]=useState<Item[]>([]),[selected,show]=useState<Item>(),[offset,move]=useState(0),[error,fail]=useState(''),[version,update]=useState(0),[busy,lock]=useState(false)
 const [search]=useSearchParams()
 const [query,find]=useState(''),[severity,filter]=useState(search.get('severity')||''),[open,only]=useState(search.has('open'))
 const suffix=demo?'&'+new URLSearchParams({q:query,severity,...(open?{open:'1'}:{})}):''
 const path='soc/'+kind,item=selected?.id===id?selected:null
 useEffect(()=>{
 let active=true
 const request=id?api<Item>(path+'/'+id).then(row=>{if(active)show(row)}):api<Item[]>(path+'?offset='+offset+suffix).then(rows=>{if(active)list(rows)})
 request.then(()=>{if(active)fail('')}).catch(e=>{if(active)fail(e.message)})
 return ()=>{active=false}
 },[path,offset,id,refresh,version,suffix])
 const advance=item&&(kind==='alerts'||item.status!=='RESOLVED')?next[item.status]:null
 const line=(row:Item,k:string)=><div key={row.id} className="entry"><small>{row.mode} · {when(row.created)}</small><span className="tag">{row.status}</span>
 <p><Link to={'/soc/'+k+'/'+row.id}>{row.title}</Link> {row.severity} {row.detector} {row.detector&&row.evidence.length+' events'}</p><code>{row.id}</code></div>
 return <>{error&&<p role="alert">{error}</p>}{!id?<article>{demo&&<div className="labrow"><label>Search {kind}<input type="search" value={query} onChange={e=>{find(e.target.value);move(0)}}/></label>{kind==='alerts'&&<label>Severity<select value={severity} onChange={e=>{filter(e.target.value);move(0)}}><option value="">All</option>{['critical','high','medium','low','informational'].map(k=><option key={k}>{k}</option>)}</select></label>}<label><input type="checkbox" checked={open} onChange={e=>{only(e.target.checked);move(0)}}/> Unresolved only</label></div>}<Grid name={kind} rows={rows} identity={r=>r.id} cols={[
 {name:'Finding',value:r=>r.title,cell:r=><Link to={'/soc/'+kind+'/'+r.id}>{r.title}</Link>},{name:'Status',value:r=>r.status,cell:r=><Badge value={r.status}/>},{name:'Origin',value:r=>r.mode},{name:'Created',value:r=>r.created,cell:r=>when(r.created)},...(kind==='alerts'?[{name:'Severity',value:(r:Item)=>r.severity,cell:(r:Item)=><Badge value={r.severity}/>},{name:'Detector',value:(r:Item)=>r.detector}]:[])
 ]} action={r=><CopyValue value={r.id}/>}/>{!rows.length&&<p>No records on this page.</p>}<Pager offset={offset} move={move} count={rows.length}/></article>:item&&<>
 <div className="invest"><article><Link to={ '/soc/'+kind}>← All {kind}</Link><h3>{item.title}</h3><div className="labrow"><Badge value={item.status}/><CopyValue value={item.id}/></div><p>{item.mode} · {item.status} · {item.disposition||'No disposition'} · {item.id}</p>
 <p>Related by the same trial or agent run within five minutes.</p>
 {item.experiment&&<Link to={'/experiments/details/'+item.experiment}>Experiment details</Link>}
 {item.incident&&<Link to={'/soc/incidents/'+item.incident}>Open incident</Link>}
 </article><article className="linked"><h3>Linked findings</h3>{kind==='incidents'?item.alerts.map(a=>line(a,'alerts')):<p>{item.severity} · {item.detector} · Evidence #{item.evidence.join(', #')}</p>}
 </article><article><h3>Investigation log</h3><form onSubmit={async e=>{e.preventDefault();const form=e.currentTarget,data=new FormData(form),status=(e.nativeEvent as SubmitEvent).submitter?.getAttribute('value')
 lock(true);fail('')
 try{await api(path+'/'+id,{status:status||null,text:data.get('text'),disposition:status==='RESOLVED'?data.get('disposition'):null});form.reset();update(n=>n+1)}
 catch(e){fail(String(e))}finally{lock(false)}
 }}>
 <label>Investigation note<input name="text" required maxLength={400} placeholder="Synthetic details only"/></label>
 {kind==='alerts'&&advance==='RESOLVED'&&<label>Disposition<select name="disposition">{['INCONCLUSIVE','CONFIRMED_POLICY_VIOLATION','BENIGN_ACTIVITY','FALSE_POSITIVE','APPLICATION_ERROR'].map(v=><option key={v}>{v}</option>)}</select></label>}
 <button disabled={busy}>Add note</button>{advance&&<button className="primary" disabled={busy} value={advance}>Mark {advance}</button>}</form>
 {item.notes.map((n,i)=><p key={i}>{when(n.created)} · {n.status} · {n.text}</p>)}
 </article></div><Timeline correlation={item.correlation} refresh={refresh+version}/></>}</>
}

function Overview({refresh}:{refresh:string}){
 const [data,set]=useState<Summary>(),[error,fail]=useState(''),[integrations,health]=useState('Checking local services…')
 useEffect(()=>{let active=true
 api<Summary>('events/summary').then(d=>{if(active){set(d);fail('')}}).catch(e=>{if(active)fail(e.message)})
 return ()=>{active=false}
 },[refresh])
 useEffect(()=>{if(demo)return;Promise.all([api<{service:string}>('agent/status'),api<{state:string}>('protection/status')]).then(([m,s])=>health('Ollama '+m.service+' · AgentShield '+s.state)).catch(()=>health('Integration check unavailable'))},[])
 return <>{error&&<p role="alert">{error}</p>}<p>{demo?'Recorded activity · Temporary case updates':integrations+' · Checked on entry'}</p>
 {data&&<><div className="researchgrid">{Object.entries({total:'Retained events',active:'Active experiments',alerts:'Active alerts',incidents:'Open incidents',denied:'Denied operations',pending:'Pending approvals',detections:'Detections'} as const).map(([k,label])=><article key={k}><small>{label}</small><h3>{String(data[k as keyof Summary])}</h3></article>)}</div>
 <article><h3>Hourly volume · {demo?'last 24 recorded hours':'past 24 hours'} UTC</h3><Bars data={data.volume} label="Hourly volume"/></article>{demo&&<div className="researchgrid"><article><h3>Recent alerts</h3>{data.recent.map(a=><p key={a.id}><Link to={'/soc/alerts/'+a.id}>{a.title} · {a.severity}</Link></p>)}</article><article><h3>Event sources</h3><Bars data={data.sources} label="Sources"/></article><article><h3>Open alert severity</h3><Bars data={data.severity} label="Severity"/></article></div>}</>}</>
}

function Replay({correlation}:{correlation?:string}){
 const [rows,set]=useState<EventRow[]>([]),[index,seek]=useState(0),[play,toggle]=useState(false),[speed,pace]=useState(1),[error,fail]=useState('')
 useEffect(()=>{let ok=true;api<EventRow[]>('events/replay').then(data=>{if(ok)set(data.filter(e=>!correlation||e.correlation===correlation))}).catch(e=>fail(e.message));return ()=>{ok=false}},[correlation])
 const row=rows[index],next=rows[index+1]
 useEffect(()=>{
  if(!play||!next)return
  const delay=Math.min(2000,Math.max(400,Date.parse(next.occurred)-Date.parse(row.occurred)))/speed
  const timer=setTimeout(()=>{seek(index+1);if(index+2>=rows.length)toggle(false)},delay)
  return ()=>clearTimeout(timer)
 },[play,row,next,index,speed,rows.length])
 if(!row)return <p>{error||'No replay selected'}</p>
 return <><div className="labrow"><span className="tag">Recorded event replay</span><span>#{row.cursor} · {when(row.occurred)}</span>
 <button disabled={!next} onClick={()=>toggle(!play)}>{play?'Pause':index?'Resume':'Play'}</button>
 <button onClick={()=>{toggle(false);seek(0)}}>Restart</button>
 <select style={{width:"auto"}} aria-label="Playback speed" value={speed} onChange={e=>pace(Number(e.target.value))}>{[1,2,4,8].map(k=><option key={k} value={k}>{k}×</option>)}</select></div>
 <div className="labrow"><input style={{maxWidth:"12rem"}} aria-label="Replay position" type="range" min={0} max={rows.length-1} value={index} onChange={e=>{toggle(false);seek(Number(e.target.value))}}/>
 <small>{index+1} / {rows.length} · Gaps scaled to 0.4–2 s</small>
 <Link to={'/soc/events/'+row.correlation}>{row.source} · {row.action} · {row.outcome}</Link></div></>
}
function useOffline(){return {last:undefined as EventRow|undefined,state:'',gap:false}}
const useActivity=demo?useOffline:useStream
export default function SOC(){
 const {page='overview',id}=useParams()
 const [paused,pause]=useState(false)
 const {last,state,gap}=useActivity(paused)
 const refresh=String(last?.cursor)
 if(!Object.hasOwn(pages,page))return <section><h1>Unknown SOC page</h1><Link to="/soc">Return to SOC Overview</Link></section>
 return <section className="lab research"><h1>{pages[page]}</h1><div className="labrow tabs">{Object.entries(pages).map(([k,v])=><Link key={k} to={'/soc/'+k}>{v}</Link>)}</div>
{demo?page==='events'||page==='overview'?<Replay key={id} correlation={id}/>:<small>Temporary investigation · Notes and status changes clear on reload</small>:<> <div className="labrow"><span className="tag">{state}</span> {last?'Last event '+when(last.occurred):'Waiting for activity'} <button onClick={()=>pause(!paused)}>{paused?'Resume':'Pause'}</button></div></>}
 {gap&&<p role="alert">Some events have aged out of retention.</p>}
 {page==='overview'?<Overview refresh={refresh}/>:page==='events'?<Timeline key={id} correlation={id} refresh={refresh}/>:<Cases key={page} kind={page} id={id} refresh={refresh}/>}</section>
}
