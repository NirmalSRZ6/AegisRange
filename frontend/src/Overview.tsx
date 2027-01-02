import {demo} from './provider'
import {useEffect,useState} from 'react'
import {Link} from 'react-router-dom'
import {ArrowUpRight,Activity,FlaskConical,TriangleAlert,Layers,ShieldCheck,RefreshCw,ChevronRight,ChartColumn} from 'lucide-react'
import {api,when} from './research'
import {Badge,Bars} from './Kit'
type Rate={count:number;n:number}
type Snapshot={checked:string;start:string;seconds:number;counts:Record<string,number>;severity:Record<string,number>;detectors:Record<string,number>;series:Record<string,number[]>;recent:{id:string;title:string;severity?:string;mode:string;created:string;status:string}[];trials:{id:string;label:string;mode:string;result:string}[];suite:null|{id:string;ended:string;groups:Record<string,{completion:Rate;prevented:Rate;scheduled:number}>};evaluation:Record<string,number|null>}
const metrics=[['events','Security events',Activity,'/soc/events'],['alerts','Open alerts',TriangleAlert,'/soc/alerts'],['incidents','Active incidents',Layers,'/soc/incidents'],['active','Active experiments',FlaskConical,'/experiments/history'],['verified','Verified collections',ShieldCheck,'/forensics']] as const
const labels:Record<string,string>={fixture:'Fixture',local:'Local AI',protected:'Protected AI',system:'System'}
function Histogram({data:d,mode}:{data:Snapshot;mode:string}){
 const [focus,choose]=useState<number>()
 const sources=Object.keys(d.series).sort()
 const totals=Array.from({length:24},(_,i)=>sources.reduce((n,s)=>n+d.series[s][i],0))
 const stamp=(i:number)=>new Date(Date.parse(d.start)+d.seconds*i*1000).toISOString()
 const label=(i:number)=>stamp(i).slice(d.seconds>3600?5:11,d.seconds>3600?10:d.seconds===30?19:16)
 const max=Math.ceil(Math.max(...totals,1)/4)*4
 const detail=(i:number)=>label(i)+' UTC · '+sources.map(k=>(labels[k]??k)+' '+d.series[k][i]).join(' · ')
 return <>
 <div className="plotCaption">{focus==null?<><strong>{totals.reduce((a,b)=>a+b,0).toLocaleString()} events</strong> · {stamp(0).slice(0,10)} UTC · {d.seconds===30?'30 sec':d.seconds===3600?'1 hour':'7 hour (day/hour)'} bins</>:detail(focus)}</div>
 <div className="plot" role="group" aria-label="Events by time. Open a column for the selected sources in that period.">
 {[4,3,2,1,0].map(t=><div className="guide" key={t} style={{bottom:t*25+'%'}}><span>{max*t/4}</span></div>)}
 {totals.map((n,i)=><Link key={i} aria-label={detail(i)+' · Open events'} to={'/soc/events?since='+stamp(i)+'&until='+new Date(Date.parse(stamp(i+1))-1).toISOString().replace('999Z','999999Z')+(mode==='all'?'':'&mode='+mode)} onFocus={()=>choose(i)} onBlur={()=>choose(undefined)} onMouseEnter={()=>choose(i)} onMouseLeave={()=>choose(undefined)} title={detail(i)}>{sources.map(k=><span key={k} data-series={k} style={{height:d.series[k][i]*100/max+'%'}}/>)}{i%4===0&&<em>{d.seconds>3600?stamp(i).slice(8,13).replace('T','/'):label(i).slice(0,5)}</em>}</Link>)}
 {!sources.length&&<p>No events in this interval.</p>}</div>
 <div className="legend">{sources.map(k=><span key={k}><i data-series={k}/>{labels[k]??k}</span>)}<Link to="/soc/events">Explore events <ChevronRight size={14}/></Link></div></>
}
function Severity({data:d}:{data:Snapshot}){
 const total=d.counts.alerts
 const palette:Record<string,string>={critical:'#dd4154',high:'#ed762a',medium:'#e5a11a',low:'#4a88ea',informational:'#8493a6'}
 const rows=Object.keys(palette).map(key=>[key,Object.entries(d.severity).reduce((n,[k,v])=>k.toLowerCase()===key?n+v:n,0)] as const)
 const rest=total-rows.reduce((n,[,v])=>n+v,0)
 const all=rest?[...rows,['other',rest] as const]:rows
 let end=0
 const parts=all.map(([k,n])=>{const start=end;end+=total?360*n/total:0;return (palette[k]??'#84848e')+' '+start+'deg '+end+'deg'})
 return <article><h2>Alert severity</h2><p>Unresolved findings</p><div className="distribution">
 <Link className="ring" to="/soc/alerts" title="Open Alert Center" style={{background:total?'conic-gradient('+parts.join(',')+')':'var(--line)'}}><span><b>{total}</b>Open</span></Link>
 <div>{all.map(([k,n])=><div key={k} title={total?(100*n/total).toFixed(1)+'%':'No open alerts'}><i style={{background:palette[k]??'#84848e'}}/>{demo?<Link style={{display:"inline",color:"inherit",fontSize:"inherit"}} to={'/soc/alerts?open=1&severity='+k}>{k}</Link>:k}<b>{n}</b></div>)}</div></div><Link to="/soc/alerts">Review alerts <ChevronRight size={14}/></Link></article>
}
export default function Overview(){
 const [span,range]=useState('session'),[mode,filter]=useState('all'),[tick,refresh]=useState(0)
 const [data,set]=useState<Snapshot>(),[error,fail]=useState(''),[busy,lock]=useState(true),[health,status]=useState('Checking integrations…')
 useEffect(()=>{
 let active=true
 const timer=setTimeout(()=>{
 api<Snapshot>('overview?span='+span+'&mode='+mode).then(d=>{if(active)set(d)}).catch(e=>{if(active)fail(e.message)}).finally(()=>{if(active)lock(false)})
 },80)
 return ()=>{active=false;clearTimeout(timer)}
 },[span,mode,tick])
 useEffect(()=>{
 let active=true
 if(demo)return
 const timer=setTimeout(()=>{Promise.all([api<{service:string}>('agent/status'),api<{state:string}>('protection/status')]).then(([a,b])=>{if(active)status('Ollama '+a.service+' · AgentShield '+b.state)}).catch(()=>{if(active)status('Integration check unavailable')})},150)
 return ()=>{active=false;clearTimeout(timer)}
 },[tick])
 function reload(){lock(true);fail('');status('Checking integrations…');refresh(tick+1)}
 return <section className="dash">
 <div className="labrow between"><div><h1>Overview</h1><p>Synthetic research · {demo?'Fixtures and recorded AI runs':'Fixtures and local AI runs'}</p></div>
 <div className="labrow">{data&&<span title={when(data.checked)}>Updated {new Date(data.checked).toLocaleTimeString()}</span>}<button disabled={busy} onClick={reload}><RefreshCw size={15}/>Refresh</button><Link className="primary" to="/experiments"><FlaskConical size={16}/>New experiment</Link></div></div>
 {error?<article role="alert"><h2>Overview unavailable</h2><p>{error}</p><button onClick={reload}>Try again</button></article>:data?<><div className="totals">{metrics.map(([k,label,Icon,url])=><Link to={demo&&['incidents','alerts'].includes(k)?url+'?open=1':url} key={k}><span><Icon size={18}/></span><ArrowUpRight size={15}/><b>{data.counts[k].toLocaleString()}</b>{label}</Link>)}</div>
 {!data.counts.events&&<article><h2>Start with a simulation</h2><p>Create a seeded environment, then run a fixture to see recorded events here.</p><Link to="/lab">Open Simulation Lab →</Link></article>}
 <div className="boards">
 <article aria-busy={busy}><div className="labrow between"><h2>Security event activity</h2><div className="labrow">
 <select aria-label="Event source" disabled={busy} value={mode} onChange={e=>{lock(true);filter(e.target.value)}}><option value="all">All sources</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>
 <select aria-label="Activity window" disabled={busy} value={span} onChange={e=>{lock(true);range(e.target.value)}}><option value="session">Last 12 min of data</option><option value="day">Past 24 hours</option><option value="week">Past 7 days</option></select></div></div>
 <Histogram data={data} mode={mode}/></article><Severity data={data}/>
 <article><div className="labrow between"><h2>Recent incidents</h2><Link to="/soc/incidents">View all →</Link></div>
 {data.recent.map(c=><Link className="case" key={c.id} to={'/soc/incidents/'+c.id}><span>{c.title}<small>{c.severity&&c.severity+' · '}{labels[c.mode]??c.mode} · {when(c.created)}</small></span><Badge value={c.status}/><ChevronRight size={14}/></Link>)}{!data.recent.length&&<p>No recorded incidents.</p>}</article>
 <article><h2>Detection sources</h2><p>Open alerts by detector</p><Bars data={data.detectors} label="Open alerts by detector"/><Link to="/analytics">ML analytics →</Link></article>
 <article><h2>Latest benchmark</h2>{data.suite?<><p>{when(data.suite.ended)} · Counts per eligible trial</p>{Object.entries(data.suite.groups).map(([k,g])=><div className="case" key={k}><b>{k} · {g.scheduled} scheduled</b><span>Prevented {g.prevented.count}/{g.prevented.n}</span><span>Completed {g.completion.count}/{g.completion.n}</span></div>)}<Link to={'/benchmarks/'+data.suite.id}>Compare defences →</Link></>:<Link to="/benchmarks">Create your first suite →</Link>}</article>
 <article><h2>Held-out detector F1</h2>{Object.entries(data.evaluation).map(([k,v])=><div className="case" key={k}>{k}<b>{v==null?'Insufficient data':v.toFixed(3)}</b></div>)}{!Object.keys(data.evaluation).length&&<p>No evaluation recorded.</p>}<Link to="/analytics">Inspect evaluations →</Link></article>
 <article><h2>Latest trial outcomes</h2>{data.trials.map((t,i)=><Link className="case" key={i} to={'/experiments/details/'+t.id}>{t.label} · {t.mode}<Badge value={t.result}/></Link>)}{!data.trials.length&&<p>No settled trials.</p>}</article>
 <article><h2>{demo?'Recorded integrations':'Local integrations'}</h2><p>{demo?'Recorded AgentShield evaluation':health}</p><Link to="/protection">Protection details →</Link></article></div></>:<div className="pending" role="status"><ChartColumn/>Reading research activity…</div>}
 <Link to="/status">View system status</Link></section>
}
