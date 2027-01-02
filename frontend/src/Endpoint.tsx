import {demo} from './provider'
import {useEffect,useState} from 'react'
import {api,when,Pager} from './research'
import {Badge,Bars,Grid,Modal} from './Kit'
type Event={record:number;utc:string;source:string;level:string;event:number;summary:string;category:string}
type Files=Record<string,{size:number;sha256:string}>
type Info={mode:string;active:string;ready_for_local:boolean;health:Record<string,string>;categories:Record<string,number>;volume:Record<string,number>;last:string;busy:boolean;error_message:string;rows:Event[];count:number;allowed:string[];sources:string[];files:string[];baseline:Files|null;current?:Files;checked:string;changes:Record<string,string>;retention:number;watch:boolean;interval:number}
const stamp=(v:string)=>v?when(v):'Never'
import {sha} from './digest'
function EndpointTable({mode,rows,inspect}:{mode:string;rows:Event[];inspect:(row:Event)=>void}){
 return <Grid name="endpoint events" rows={rows} identity={r=>r.source+r.record} cols={[{name:'Mode',value:()=>mode},{name:'Time',value:r=>r.utc,cell:r=>when(r.utc)},{name:'Event ID',value:r=>r.event},{name:'Source',value:r=>r.source},{name:'Category',value:r=>r.category},{name:'Level',value:r=>r.level,cell:r=><Badge value={r.level}/>},{name:'Summary',value:r=>r.summary}]} action={r=><button onClick={()=>inspect(r)}>Inspect #{r.record}</button>}/>
}
function EndpointCharts({state}:{state:Info}){return <div className="researchgrid"><article><h3>Events by category</h3><Bars data={state.categories} label="Category counts"/></article><article><h3>Hourly volume · UTC</h3><Bars data={state.volume} label="Events per hour"/></article></div>}
function Fixture(){
 const [state,show]=useState<Info>(),[error,fail]=useState(''),[selected,inspect]=useState<Event>(),[category,filter]=useState(''),[result,set]=useState('')
 const mode='Synthetic'
 useEffect(()=>{api<Info>('endpoint').then(show).catch(e=>fail(String(e)))},[])
 async function verify(changed:boolean){
  const original='Lumen sample policy v1',before=await sha(original),after=await sha(changed?'Lumen sample policy v2':original)
  set((before===after?'Unchanged':'Modified')+' · SHA-256\nBaseline '+before+'\nSample '+after)
 }
 return <section className="lab research"><h1>Endpoint Security</h1><article className="scope"><h3>Synthetic endpoint data</h3><p>Windows monitoring requires installation and explicit local approval. These fixtures never access your device.</p></article>
 {error&&<p role="alert">{error}</p>}{state&&<><article><h3>Collection health</h3> {Object.entries(state.health).map(([k,v])=><div key={k} className="labrow">{k}<Badge value={v}/></div>)}</article>
  <EndpointCharts state={state}/>
 <article><h3>Events</h3><label>Category<select value={category} onChange={e=>filter(e.target.value)}><option value="">All</option>{Object.keys(state.categories).map(k=><option key={k}>{k}</option>)}</select></label>
  <EndpointTable mode={mode} rows={state.rows.filter(r=>!category||r.category===category)} inspect={inspect}/></article> {selected&&<Modal title="Event details" close={()=>inspect(undefined)} side><p>{mode} · Metadata only</p><pre>{JSON.stringify(selected,null,2)}</pre></Modal>}
 <article><h3>File integrity</h3><p>Compare two bundled sample strings using the browser’s SHA-256 implementation.</p><div className="labrow"><button onClick={()=>verify(false)}>Verify original</button><button onClick={()=>verify(true)}>Compare modified sample</button></div><pre role="status">{result}</pre></article>
 </>}</section>
}
export default demo?Fixture:Endpoint
function Endpoint(){
 const [local,change]=useState(false)
 return <section className="lab research"><h1>Endpoint Security</h1><div className="tabs labrow"><button aria-pressed={!local} onClick={()=>change(false)}>Synthetic demonstration</button><button aria-pressed={local} onClick={()=>change(true)}>Local monitoring</button></div>
 <Scope key={String(local)} local={local}/></section>
}
function Scope({local}:{local:boolean}){
 const mode=local?'local':'demo'
 const [state,show]=useState<Info>(),[error,fail]=useState(''),[busy,lock]=useState(false),[code,key]=useState(''),[offset,move]=useState(0),[selected,inspect]=useState<Event>(),[pending,confirm]=useState<{action:string;text:string;payload:object}>(),[unlocked,unlock]=useState(!local),[tick,refresh]=useState(0)
 useEffect(()=>{
 if(!unlocked)return
 let active=true,timer=0
 async function read(){
 try{const s=await api<Info>('endpoint',{mode,action:'status',code,offset})
 if(active){show(s);if(s.active===mode&&(local||s.watch))timer=window.setTimeout(read,5000)}}
 catch(e){if(active){fail(String(e));if(local){unlock(false);show(undefined);key('');inspect(undefined);confirm(undefined)}}}
 }
 if(!busy)void read()
 return ()=>{active=false;clearTimeout(timer)}
 },[mode,local,offset,code,unlocked,tick,busy])
 async function send(action:string,payload:object={},text=''){
 if(text){confirm({action,payload,text});return}
 lock(true);fail('')
 try{const result=await api<Info>('endpoint',{mode,action,code,...payload})
 show(result);move(0);confirm(undefined)}
 catch(e){fail(String(e));confirm(undefined)}finally{lock(false)}
 }
 const running=state?.active===mode
 return <>
 <article className={local?"scope private":"scope"}><small>{local?'LOCAL MONITORING · PRIVATE':'SYNTHETIC DEMONSTRATION · FIXTURES ONLY'}</small>
 <p>{local?'Windows metadata only. Requires a separately authorized local session. Unlocking does not start collection.':'Seven fixed samples illustrate the available categories. No Windows events are read.'} Records stay separate from research, models and reports. Switching views does not stop an active session.</p>
 {!unlocked&&<form onSubmit={e=>{e.preventDefault();fail('');unlock(true)}}><label>Session code<input type="password" autoComplete="off" required value={code} onChange={e=>key(e.target.value)}/></label><button>Unlock private view</button></form>}
 {unlocked&&local&&<button onClick={()=>{unlock(false);key('');show(undefined);inspect(undefined)}}>Lock view</button>}</article>
 {error&&<p role="alert">{error}</p>}
 {unlocked&&state&&<>
 <article><div className="labrow between"><h3>Collection status</h3><Badge value={state.active==='disabled'?'Disabled':running?'Active · '+mode:'Other mode active'}/><button onClick={()=>{fail('');refresh(x=>x+1)}}>Refresh</button></div>
 <p>{state.busy?'Collecting metadata…':'Last successful batch · '+stamp(state.last)} · {state.count} retained · limit {state.retention}</p>
 {state.error_message&&<p role="alert">{state.error_message}</p>}
 {Object.entries(state.health).map(([k,v])=><div key={k} className="labrow">{k}<Badge value={v}/></div>)}
 {running?<button className="primary" disabled={busy} onClick={()=>void send('stop')}>Stop monitoring</button>:<form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void send('start',{channels:local?f.getAll('channel'):state.sources,watch:f.has('watch'),interval:Number(f.get('interval')||60)},local?'Read only the selected Windows channels for up to one hour on this computer?':'')}}>
 {local&&state.sources.map((s,i)=><label key={s}><input type="checkbox" name="channel" value={s} defaultChecked={i<2}/>{s}</label>)}
 {!local&&state.baseline&&<label><input name="watch" type="checkbox"/>Recheck registered files for up to one hour</label>}
 {(local||state.baseline)&&<label>Polling interval in seconds<input name="interval" type="number" min={30} max={300} defaultValue={60}/></label>}
 <button className="primary" disabled={busy||state.active!=='disabled'}>{local?'Start local monitoring':'Start demonstration'}</button></form>}
 {!local&&!state.ready_for_local&&<p>Windows adapter locked in this session.</p>}</article>
 <EndpointCharts state={state}/>
 <article><h3>Events · {local?'Local only':'Demonstration'}</h3>
 <EndpointTable mode={mode} rows={state.rows} inspect={inspect}/>
 <Pager offset={offset} count={state.rows.length} move={move} size={25}/></article>
 {selected&&<Modal title="Event details" close={()=>inspect(undefined)} side><p>{mode} · Metadata only</p><pre>{JSON.stringify(selected,null,2)}</pre></Modal>}
 {!local&&<article><h3>File integrity</h3><p>Project test directory · .integrity-lab · 256 KiB maximum per file. A change needs review and does not establish malicious activity.</p>
 {!state.files.length?<form onSubmit={e=>{e.preventDefault();void send('register',{files:new FormData(e.currentTarget).getAll('files')})}}>{state.allowed.map(file=><label key={file}><input name="files" type="checkbox" defaultChecked value={file}/>{file}</label>)}<button disabled={busy||running}>Register test directory</button></form>:<><p>Approved · {state.files.join(', ')} · {state.baseline?'Baseline recorded':'No baseline'}</p>
 <div className="labrow">{state.baseline?<><button disabled={busy} onClick={()=>void send('verify')}>Verify now</button><button disabled={busy||running} onClick={()=>void send('replace',{},'Replace current reference hashes with the latest test files?')}>Replace baseline</button></>:<button disabled={busy||running} onClick={()=>void send('baseline')}>Create baseline</button>}</div></>}
 <p>{Object.keys(state.current??{}).length} files hashed · Last checked {stamp(state.checked)}</p>
 {Object.entries(state.changes).map(([k,v])=><details key={k}><summary>{k} · {v}</summary><code>Baseline {state.baseline?.[k]?.sha256??'Absent'}</code><code>Current {state.current?.[k]?.sha256??'Absent'}</code></details>)}
 {running&&<p>Stop monitoring before registering or replacing a baseline.</p>}</article>}
 <article><h3>Privacy and retention</h3><p>Stored locally until cleared. Only the most recent records are retained. Clearing resets the current scope, cursor and baseline. Monitored files remain untouched.</p>
 <form onSubmit={e=>{e.preventDefault();const retention=Number(new FormData(e.currentTarget).get('limit'));void send('retention',{retention},retention<state.retention?'Reduce retention and discard records above the new limit?':'')}}><label>Maximum events<input type="number" min={50} max={500} name="limit" key={state.retention} defaultValue={state.retention}/></label><button disabled={busy}>Update limit</button></form>
 <button disabled={busy||state.active!=='disabled'} onClick={()=>void send('clear',{},'Clear this '+mode+' store and reset its reference metadata?')}>Clear stored records</button></article></>}
 {pending&&<Modal title="Confirm scope" close={()=>confirm(undefined)}><p>{pending.text}</p><div className="labrow"><button onClick={()=>confirm(undefined)}>Cancel</button><button className="primary" disabled={busy} onClick={()=>void send(pending.action,{...pending.payload,confirm:true})}>Confirm {pending.action}</button></div></Modal>}
 </>}
