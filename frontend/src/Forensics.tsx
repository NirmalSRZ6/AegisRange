import {demo} from './provider'
import {useState,useEffect} from 'react'
import {useNavigate,useParams,Link,useSearchParams} from 'react-router-dom'
import {CopyValue} from './Kit'
import {download,api,when,Pager,root} from './research'

export type Card={id:string;incident:string|null;experiment:string|null;questions?:number;created:string;mode:string;integrity:string;checksum:string}
export type Evidence={id:string;record:string;occurred:string;kind:string;source:string;digest:string;bytes:number;data:Record<string,unknown>}
type Collection=Card&{manifest:{gaps:string[]};items:Evidence[]}
type Action={created:string;action:string;result:string;note:string;actor:string;reference:string}
type Source={id:string;title:string;created:string;mode:string;config?:{scenario:string;mode:string}}

function Replay({items,verify}:{items:Evidence[];verify:(id:string)=>void}){
 const [params]=useSearchParams()
 const [kind,filter]=useState(''),[speed,pace]=useState(1),[compress,skip]=useState(true),[playing,play]=useState(false),[cursor,seek]=useState(()=>Math.max(0,items.findIndex(i=>i.id===params.get('item'))))
 const rows=items.filter(x=>!kind||x.kind===kind)
 const row=rows[cursor],next=rows[cursor+1]
 const gap=next&&row?Date.parse(next.occurred)-Date.parse(row.occurred):0
 const ms=compress?Math.min(2000,gap):gap
 useEffect(()=>{
 if(playing&&next){const timer=window.setTimeout(()=>{seek(cursor+1);if(cursor+2>=rows.length)play(false)},Math.min(2147483647,Math.max(40,ms/speed)));return ()=>clearTimeout(timer)}
 },[cursor,playing,next,ms,speed,rows.length])
 function jump(n:number){play(false);seek(n)}
 const index=(k:string)=>rows.findIndex(x=>x.kind===k)
 return <article><h3>Historical Replay</h3><p>Read-only reconstruction · UTC · Equal timestamps have uncertain order. Snapshot values reflect collection time. Shared identifiers do not establish cause.</p>
 <div className="labrow"><label>Category<select value={kind} onChange={e=>{filter(e.target.value);jump(0)}}><option value="">All events</option>{[...new Set(items.map(i=>i.kind))].map(k=><option key={k}>{k}</option>)}</select></label>
 <label>Speed<select value={speed} onChange={e=>pace(Number(e.target.value))}>{[.5,1,2,5,10].map(x=><option key={x} value={x}>{x}×</option>)}</select></label>
 <button aria-pressed={compress} onClick={()=>skip(!compress)}>{compress?'Gaps compressed to 2s':'Real intervals'}</button></div>
 <div className="labrow"><button onClick={()=>jump(0)}>Restart</button><button disabled={!cursor} onClick={()=>jump(cursor-1)}>Previous event</button><button className="primary" disabled={!next} onClick={()=>play(!playing)}>{playing?'Pause':'Play'}</button><button disabled={!next} onClick={()=>jump(cursor+1)}>Next event</button>
 {['alert','policy'].map(k=><button key={k} disabled={index(k)<0} onClick={()=>jump(index(k))}>Jump to {k}</button>)}</div>
 {row&&<><label>Timeline · {cursor+1} of {rows.length}<input type="range" min={0} max={rows.length-1} value={cursor} onChange={e=>jump(Number(e.target.value))}/></label>
 <div className="analysisSplit"><section className="entry"><small>{row.occurred} · {row.source}</small><h3>{row.kind} · {String(row.data.action??row.data.tool??row.source)}</h3><code>{row.id} · {row.bytes} bytes</code>
 <code>SHA-256 {row.digest}</code><CopyValue value={row.digest}/><p>Source record {row.record}</p><pre>{JSON.stringify(row.data,null,2)}</pre><button onClick={()=>verify(row.id)}>Verify item</button></section><section>
 <h3>Incident Reconstruction</h3><div className="sequence">{rows.map((r,i)=><button className="choice" key={r.id} aria-pressed={i===cursor} onClick={()=>jump(i)}><span>{r.occurred} · {r.source}</span>{r.kind} · {String(r.data.action??r.data.tool??r.record)} {String(r.data.outcome??'')}</button>)}</div></section></div></>}
 </article>
}

export default function Forensics(){
 const {id}=useParams(),go=useNavigate()
 const [kind,choose]=useState('incident'),[offset,move]=useState(0),[page,turn]=useState(0),[logPage,logTurn]=useState(0)
 const [sources,options]=useState<Source[]>([]),[cards,list]=useState<Card[]>([]),[data,set]=useState<Collection>(),[log,history]=useState<Action[]>([]),[error,fail]=useState(''),[check,verified]=useState(''),[reload,update]=useState(0),[busy,lock]=useState(false),[before,compare]=useState<Evidence>()
 const c=data?.id===id?data:undefined,path='evidence/'+id
 useEffect(()=>{
 let ok=true
 async function load(){
 try{
 if(!id){const [a,b]=await Promise.all([api<Source[]>((kind==='incident'?'soc/incidents':'experiments')+'?offset='+page),api<Card[]>('evidence?offset='+offset)])
 if(ok){options(a);list(b)}}else{
 const r=await api<Collection>(path+'/view',null)
 if(ok)set(r)}
 }catch(e){if(ok)fail(String(e))}
 }
 void load()
 return ()=>{ok=false}
 },[id,path,kind,page,offset,reload])
 useEffect(()=>{
 if(!c)return
 let ok=true
 api<Action[]>(path+'/custody?offset='+logPage).then(a=>{if(ok)history(a)}).catch(e=>{if(ok)fail(String(e))})
 return ()=>{ok=false}
 },[c,path,logPage])
 async function verify(item?:string,alter=false){
 lock(true)
 try{const r=await api<{status:string}>(path+'/verify'+(item?'?item='+item:alter?'?alter=1':''),null)
 verified((item?'Item '+item:alter?'Modified copy':'Collection')+' · '+r.status);update(n=>n+1)}
 catch(e){fail(String(e))}finally{lock(false)}
 }
 const snapshot=c?.items.find(i=>i.kind==='snapshot')
 return <section className="lab research"><h1>Forensics Center</h1><div className="tabs labrow"><Link to="/forensics">Evidence Collections</Link>{c&&<button onClick={()=>document.getElementById('handling')?.scrollIntoView()}>Handling history</button>}</div>
 {error&&<p role="alert">{error}</p>}
 {!id?<>{demo?<article><h3>Preserved evidence</h3><p>Recorded collections · Verify the published digests or replay the timeline. Capturing new evidence requires local installation.</p></article>:<><article><h3>Preserve evidence</h3><form onSubmit={async e=>{e.preventDefault();lock(true);fail('')
 try{const d=await api<Card>('evidence',{kind,key:new FormData(e.currentTarget).get('key')});verified('');compare(undefined);logTurn(0);go('/forensics/'+d.id)}
 catch(e){fail(String(e))}finally{lock(false)}}}>
 <label>Source<select value={kind} onChange={e=>{choose(e.target.value);turn(0);options([])}}><option value="incident">Incident</option><option value="experiment">Experiment</option></select></label>
 <label>Case<select name="key" required><option value="">Select record</option>{sources.map(s=><option key={s.id} value={s.id}>{s.title??s.config?.scenario} · {s.mode??s.config?.mode} · {when(s.created)} · {s.id.slice(0,8)}</option>)}</select></label>
 <button disabled={busy} className="primary">Collect evidence</button></form><Pager offset={page} move={turn} count={sources.length}/></article></>}
 <article><h3>Evidence Collections</h3>{!cards.length&&<p>No collections on this page.</p>}{cards.map(card=><div className="entry" key={card.id}><span className="tag">{card.integrity}</span> <Link to={'/forensics/'+card.id} onClick={()=>{verified('');compare(undefined);logTurn(0)}}>{card.mode} · {when(card.created)} · {card.id.slice(0,8)}</Link></div>)}<Pager offset={offset} move={move} count={cards.length}/></article></>:c&&<>
 <article className="analysisSplit"><section><small>{c.mode} · {when(c.created)}</small><h3>Evidence Details</h3><code>{c.id} · {c.items.length} captured records</code>
 <p>Incident {c.incident??'N/A'} · Experiment {c.experiment??'N/A'}</p><code>Manifest SHA-256 {c.checksum}</code><CopyValue value={c.checksum}/>{c.incident&&<p><Link to={'/soc/incidents/'+c.incident}>Review linked incident</Link></p>}
 <Link to={'/investigator/'+c.id}>{demo?'Explore recorded questions':'Investigate with local AI'}</Link></section><section><h3>Integrity Verification</h3><div className="labrow"><span className="tag">{c.integrity}</span><button disabled={busy} className="primary" onClick={()=>verify()}>Verify collection</button></div>
 {check&&<p role="status">{check}</p>}{c.manifest.gaps.map(g=><p key={g} role="alert">{g}</p>)}
 <p>{demo?'Public projection digests':'Local digests'} detect changes against the stored manifest. They cannot authenticate an investigator or establish legal admissibility.</p>
{demo?<div className="labrow"><button disabled={busy} onClick={()=>verify(undefined,true)}>Test modified copy</button><button onClick={()=>download(c,'collection')}>Download collection JSON</button><Link to="/reports">Sample reports</Link></div>:<> <div className="labrow">{['pdf','json','csv','zip'].map(k=><a key={k} href={root+path+'/export/'+k}>Download {k.toUpperCase()}</a>)}</div></>}
 {!demo&&snapshot&&<details><summary>Compare snapshot metadata</summary><pre>{JSON.stringify(snapshot.data,null,2)}</pre><form onSubmit={async e=>{e.preventDefault()
 try{const other=await api<Collection>('evidence/'+new FormData(e.currentTarget).get('other')+'/view',null)
 const old=other.items.find(x=>x.kind==='snapshot')
 if(!old||old.data.simulation!==snapshot.data.simulation)throw Error('Select a snapshot of the same simulation')
 compare(old)}catch(e){fail(String(e))}}}><label>Other collection ID<input name="other" required pattern="[a-f0-9-]{36}"/></label><button aria-label="Compare snapshot">Compare</button></form>
 {before&&<><p>{before.data.digest===snapshot.data.digest?'Matching source digest':'Different source digest'}</p><pre>{JSON.stringify(before.data,null,2)}</pre></>}</details>}</section></article>
 <Replay key={c.id} items={c.items} verify={verify}/>
 <article id="handling"><h3>Evidence Handling History</h3>{demo&&<p>Study actions through December 31, 2026. New notes disappear on reload.</p>}<form onSubmit={async e=>{e.preventDefault();const form=e.currentTarget
 try{await api(path+'/notes',{note:new FormData(form).get('note')});form.reset();logTurn(0);update(n=>n+1)}catch(e){fail(String(e))}}}>
 <label>Investigation note<input name="note" placeholder="Synthetic information only" maxLength={300} required/></label><button>Add note</button></form>
 {log.map(a=><p className="timeline" key={a.created+a.action}>{when(a.created)} · {a.actor} · {a.action} · {a.result} {a.reference} {a.note}</p>)}<Pager offset={logPage} move={logTurn} count={log.length} size={50}/></article></>}
 </section>
}
