import {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import logo from './mark.svg'
import './showcase.css'

type Frame={time:string,kind:string,action?:string,detector?:string,evidence?:number[],rules?:string[],cursor?:number,severity?:string,outcome?:string}
type Recording={id:string,title:string,description:string,events:Frame[],review:null|{question:string,model:string,advice:string}}
type Sample={cases:Recording[],evaluation:{source:string,windows:number,models:{name:string,fp:number,fn:number}[]}}
const pages=['Case explorer','Research results','Integrity']
const fragments=['cases','research','integrity']
const current=()=>Math.max(0,fragments.indexOf(location.hash.slice(1)))
function Viewer({data,digest}:{data:Sample,digest:string}){
  const [page,show]=useState(current), [selected,select]=useState(0), [step,seek]=useState(0)
  const [playing,play]=useState(false), [search,filter]=useState('')
  const [dark,theme]=useState(()=>matchMedia('(prefers-color-scheme: dark)').matches)
  const [kind,narrow]=useState('All'), [metric,compare]=useState<'fp'|'fn'>('fp')
  useEffect(()=>{
    const change=()=>{show(current());play(false)}
    window.addEventListener('hashchange',change)
    return ()=>window.removeEventListener('hashchange',change)
  },[])
  useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light'},[dark])
  const {cases,evaluation}=data
  const {description,title,events,review}=cases[selected]
  const frame=events[step], last=events.length-1
  const all=cases.flatMap(c=>c.events)
  function jump(n:number){play(false);seek(n);narrow("All")}
  function open(n:number){jump(0);select(n)}
  useEffect(()=>{
    if(!playing)return
    const tick=setTimeout(()=>{seek(step+1); if(step+1===last)play(false)},1300)
    return ()=>clearTimeout(tick)
  },[playing,step,last])
  const matches=cases.filter(c=>(c.id+' '+c.title+' '+c.description).toLowerCase().includes(search.trim().toLowerCase()))
  return <main>
    <header><img src={logo} alt="" width="42"/><strong>AegisRange</strong><span>Interactive Demo • Synthetic Data</span><a className="source" href="https://github.com/NirmalSRZ6/AegisRange" target="_blank" rel="noopener noreferrer">GitHub ↗</a><button onClick={()=>theme(!dark)}>{dark?'Light theme':'Dark theme'}</button>
    <button onClick={()=>{location.hash='cases';show(0);filter('');open(0);compare('fp');theme(matchMedia('(prefers-color-scheme: dark)').matches)}}>Reset demo</button></header>
    <h1>Security overview</h1>
    <p>Explore recorded synthetic experiments. Live AI, policy checks and monitoring require local installation.</p>
    <section className="counts">{[['Cases',cases.length],['Operations',all.filter(x=>x.kind==='Operation').length],['Blocked',all.filter(x=>x.outcome==='BLOCKED').length],['Alerts',all.filter(x=>x.kind==='Alert').length]].map(([label,value])=><div key={label}><strong>{value}</strong>{label}</div>)}</section>
    <nav aria-label="Demonstration">{pages.map((name,i)=><button key={name} aria-pressed={page===i} onClick={()=>{play(false);location.hash=fragments[i];show(i)}}>{name}</button>)}</nav>
    {page===0&&<div className="columns">
      <aside><small>Scenario library</small><label>Find a scenario<input type="search" value={search} maxLength={80} onChange={e=>filter(e.target.value)}/></label>
      {matches.map(c=><button key={c.id} onClick={()=>open(cases.indexOf(c))} aria-pressed={cases[selected]===c}><small>{c.id}</small>{c.title}</button>)}
      {!matches.length&&<p>No results. Try the case number.</p>}</aside>
      <article><small>Incident timeline · {cases[selected].id}</small><h2>{title}</h2><p>{description}</p>
        <div className="bar"><button onClick={()=>jump(0)}>Restart</button>
        <button disabled={!last} onClick={()=>{narrow('All');if(step===last)seek(0);play(!playing)}}>{playing?'Pause':'Play'}</button>
        <button disabled={step===last} onClick={()=>jump(step+1)}>Next</button>
        <input type="range" min="0" max={last} value={step} onChange={e=>jump(Number(e.target.value))} aria-label="Replay position"/>
        {step+1} / {events.length}</div>
        <div className="filters" role="group" aria-label="Filter security events">{['All','Operation','Alert','Detection'].map(k=><button key={k} aria-pressed={kind===k} onClick={()=>{play(false);narrow(k);const first=events.findIndex(x=>k==='All'||k===x.kind);if(first>=0)seek(first)}}>{k} · {events.filter(x=>k==='All'||k===x.kind).length}</button>)}</div>
        {kind!=='All'&&!events.some(x=>x.kind===kind)&&<p role="status">No matching events. Select All to return to the timeline.</p>}
        <div className="timeline">{events.map((item,i)=>(kind==='All'||kind===item.kind)&&<button key={i} aria-pressed={step===i} onClick={()=>{play(false);seek(i)}}><time>{item.time.slice(11,23)} UTC</time><b>{item.kind}</b><span>{item.action?.replaceAll('_',' ')??item.detector??item.rules?.join(', ')} {item.severity}</span></button>)}</div>
        {(kind==='All'||kind===frame.kind)&&<><h3 aria-live="polite">{frame.kind} details · {step+1}</h3>
        <dl>{Object.entries(frame).filter(([k])=>!['kind','time','evidence'].includes(k)).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{String(v).replaceAll('_',' ')||'None'}</dd></div>)}</dl>
        {frame.evidence?.map(n=>{const index=events.findIndex(f=>f.cursor===n)
          return index<0?<span key={n}>Reference {n} outside extract </span>:<button key={n} onClick={()=>jump(index)}>View operation {n}</button>})}
        </>}
        {review&&<section><h3>Recorded AI review</h3><p>{review.question}</p><strong>{review.advice}</strong><p>{review.model} · Experimental suggestion for human review. No action taken.</p></section>}
      </article>
    </div>}
    {page===1&&<article><small>Previously recorded experiment · {evaluation.source}</small><h2>Detection trade-offs</h2>
      <p>{evaluation.windows} held-out synthetic windows. These results come from a separate evaluation dataset.</p>
      <div className="filters">{(['fp','fn'] as const).map(k=><button key={k} aria-pressed={metric===k} onClick={()=>compare(k)}>{k==='fp'?'False alarms':'Missed detections'}</button>)}</div>
      <figure><figcaption>{metric==='fp'?'False positives among 130 benign windows':'False negatives among 50 positive windows'}</figcaption>
      {evaluation.models.map(m=><div className="measure" key={m.name}><strong>{m.name}</strong><svg viewBox="0 0 400 22" role="img" aria-label={m.name+' '+m[metric]}><rect width="400" height="22" rx="4" fill="var(--bg)"/><rect width={400*m[metric]/(metric==='fp'?130:50)} height="22" rx="4" fill="var(--accent)"/></svg><b>{m[metric]}</b></div>)}</figure>
      <table><thead><tr><th>Detector</th><th>False positives</th><th>False negatives</th></tr></thead><tbody>{evaluation.models.map(m=><tr key={m.name}><th>{m.name}</th><td>{m.fp}</td><td>{m.fn}</td></tr>)}</tbody></table>
      <p>The behaviour forest raised fewer false alarms but missed more positive windows. The hybrid retained every rule finding and added a false alarm. These counts do not establish performance on real endpoints.</p></article>}
    {page===2&&<article><small>Integrity check</small><h2>Recording digest matches</h2><p>The browser checked the SHA-256 of the bundled JSON against the expected digest built into this viewer. This detects a changed download. It cannot establish who created the recordings.</p><code>{digest}</code><p>The download contains only these synthetic extracts and the comparison table.</p><a href="/report.json" download>Download synthetic report (JSON)</a></article>}
  </main>
}
const root=createRoot(document.getElementById('root')!)
async function start(){
  const response=await fetch('/sample.json')
  if(!response.ok)throw Error()
  const raw=await response.arrayBuffer()
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),b=>b.toString(16).padStart(2,'0')).join('')
  if(digest!=='cdf10b28ee5e453b9541bad8acf531f1a64de83bba4865389ce1df26dbb8f8bc')throw Error()
  root.render(<Viewer data={JSON.parse(new TextDecoder().decode(raw))} digest={digest}/>)
}
root.render(<p role="status">Checking recordings…</p>)
start().catch(()=>root.render(<p role="alert">Unable to verify recordings. Reload to retry.</p>))
