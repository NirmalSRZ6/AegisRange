import {demo} from './provider'
import {lazy,Suspense,useState,useEffect} from 'react'
import {NavLink,Link,Routes,Route,Navigate,useLocation} from 'react-router-dom'
import {Bot,Activity,Boxes,Database,Info,LayoutGrid,Moon,RefreshCw,Server,ShieldCheck,Sun,Tag,Layers,Monitor,Scale,Fingerprint,ScanSearch,ChartNoAxesCombined,Radar,FlaskConical,History,PanelLeft,Search,Settings,ChevronDown,FileText,Radio,TriangleAlert,FolderOpen,Menu,ChevronRight,type LucideIcon} from 'lucide-react'
import {getStatus,type Status} from './status'
import {Modal} from './Kit'
import Overview from './Overview'
import {Pending} from './pending'
const mark=new URL('./mark.svg',import.meta.url).href
const Benchmark=lazy(()=>import('./Benchmark'))
const Forensics=lazy(()=>import('./Forensics'))
const Investigator=lazy(()=>import('./Investigator'))
const Endpoint=lazy(()=>import('./Endpoint'))
const Analytics=lazy(()=>import('./Analytics'))
const SOC=lazy(()=>import('./SOC'))
const Experiments=lazy(()=>import('./Experiments'))
const Protection=lazy(()=>import('./Protection'))
const Agent=lazy(()=>import('./Agent'))
const Lab=lazy(()=>import('./Lab'))

const groups:[string,[string,LucideIcon,string][]][]=[
 ['Workspace',[['/',LayoutGrid,'Overview']]],
 ['Laboratory',[['/lab',Boxes,'Simulation Lab'],['/experiments',FlaskConical,'Scenario Library'],['/experiments/history',History,'Run history']]],
 ['AI security',[['/agent',Bot,'Agent Workspace'],['/protection',ShieldCheck,'Protection Center']]],
 ['Security operations',[['/soc',Radar,'SOC Monitor'],['/soc/events',Radio,'Live events'],['/soc/alerts',TriangleAlert,'Alerts'],['/soc/incidents',FolderOpen,'Incidents'],['/endpoint',Monitor,'Endpoint Security']]],
 ['Research',[['/analytics',ChartNoAxesCombined,'ML Analytics'],['/benchmarks',Scale,'Benchmark Center']]],
 ['Forensics',[['/forensics',Fingerprint,'Forensics Center'],['/investigator',ScanSearch,'AI Investigator']]],
 ['System',[['/reports',FileText,'Reports'],['/status',Activity,'System status'],['/settings',Settings,'Settings'],['/project',Info,'Project information']]]]
const entries=groups.flatMap(([group,links])=>links.map(([to,Icon,title])=>({to,Icon,title,group})))
function Health(){
 const here=useLocation().pathname
 const [health,set]=useState('Local API')
 useEffect(()=>{
 const c=new AbortController()
 async function check(){
 try{const s=await getStatus(AbortSignal.any([c.signal,AbortSignal.timeout(6000)]))
 set(s?.database==='ready'?'API online':s?'Database issue':'No status')}catch{if(!c.signal.aborted)set('API offline')}}
 if(here==='/status'||here.startsWith('/forensics/'))return
 const delay=setTimeout(check,2200),poll=setInterval(check,30000)
 return ()=>{clearTimeout(delay);clearInterval(poll);c.abort()}
 },[here])
 return <Link className="health" data-ok={health==='API online'} to="/status"><i/>{health}</Link>
}

const workspace=demo?'Demo workspace':'Local workspace'
const key=(name:string)=>demo?'public.'+name:name
function read(name:string){try{return localStorage.getItem(key(name))?.slice(0,180)}catch{return null}}
function DemoInfo(){
 return <article><h3>Interactive Demo • Synthetic Data</h3>
 <p>Explore recorded experiments and AI sessions. Changes and notes stay in this tab until reload. Only appearance preferences persist.</p>
 <p>No live monitoring, inference or enforcement. Install locally for research tools.</p>
 <div className="labrow"><a href="https://github.com/NirmalSRZ6/AegisRange#readme" target="_blank" rel="noreferrer">GitHub & setup ↗</a>
 <button onClick={()=>{if(window.confirm('Clear temporary changes and reset appearance?')){
 try{for(const k of ['theme','folded','mini'])localStorage.removeItem(key(k))}catch{/* Storage unavailable */}
 window.history.replaceState(null,'','/');location.reload()
 }}}>Reset Demo</button></div></article>
}
const Samples=lazy(()=>import('./Samples'))
function Reports(){
 return <><h1>Reports</h1><p>Select a stored result to review its scope and download the available formats.</p>
 {demo&&<Samples/>}<div className="researchgrid">{[['/benchmarks','Benchmark suites','PDF · CSV · JSON'],['/forensics','Evidence collections','Verified records and custody'],['/investigator','Investigation transcripts','Cited findings and limitations'],['/analytics','Detector evaluations','CSV · JSON'],['/experiments/history','Experiment results','Trial details and reproducibility']].map(([to,title,info])=><article key={to}><FileText/><h3>{title}</h3><p>{info}</p><Link to={to}>Browse results →</Link></article>)}</div></>
}
function SystemStatus(){
  const [attempt,retry]=useState(0)
  const [result,set]=useState<Status|string|null>('Checking local services…')
  useEffect(()=>{
    const controller=new AbortController()
    let active=true
    const timer=setTimeout(()=>controller.abort(),5000)
    getStatus(controller.signal).then(data=>{if(active)set(data)}).catch(error=>{
      if(active)set(error instanceof TypeError || controller.signal.aborted?'Backend disconnected. Check the local server and try again.':'Could not read the API response.')
    }).finally(()=>clearTimeout(timer))
    return ()=>{active=false;clearTimeout(timer);controller.abort()}
  },[attempt])
  const loading=result==='Checking local services…'
  return <>
    <div className="flex flex-wrap items-center justify-between gap-4"><h1>System status</h1>
      <button className="primary" disabled={loading} onClick={()=>{set('Checking local services…');retry(attempt+1)}}><RefreshCw size={16}/>Refresh</button></div>
    <article aria-live="polite">{typeof result==='string'?<p role={loading?'status':'alert'}>{result}</p>:!result?'No status data returned.':<>
      <dl>{([[Server,'Backend','Available'],[Database,'Database',result.database==='ready'?'Ready':'Unavailable'],[Tag,'Application version',result.version],[Layers,'Development phase','Phase '+result.phase]] as const).map(([Icon,label,value])=>
        <div key={label}><dt><Icon size={20}/>{label}</dt><dd>{value}</dd></div>)}</dl>
      <p>Checked at {new Date(result.timestamp).toLocaleString()}</p></>}</article>
  </>
}

function Project(){
  return <><h1>Project information</h1><article><small>AEGISRANGE</small>
    <h3>AI Security Evaluation and Cyber Defence Research Platform</h3>
    {demo?<DemoInfo/>:<p>Nirmal S · CSE (Cyber Security) · Class of 2028</p>}
    <h4>Research objective</h4><p>Measure prevention and detection separately using repeatable synthetic experiments. AgentShield can check catalog permissions for the nine simulated tools when connected locally.</p>
    <h4>Research workflow</h4><p>Study controlled scenarios and compare advisory detectors in ML Analytics. Compare benchmark trials and investigate preserved evidence locally.</p>
    </article></>
}


export default function App(){
 const [dark,toggle]=useState(()=>read('theme')==='dark')
 const [mini,collapse]=useState(()=>read('mini')==='true')
 const [folded,fold]=useState<string[]>(()=>groups.map(([k])=>k).filter(k=>read('folded')?.split('|').includes(k)))
 const [panel,open]=useState(''),[query,search]=useState('')
 const path=useLocation().pathname
 const here=entries.filter(({to})=>path===to||path.startsWith(to+'/')).at(-1)??entries[0]
 function dismiss(){open('');search('')}
 useEffect(()=>{try{localStorage.setItem(key('theme'),dark?'dark':'light');localStorage.setItem(key('mini'),String(mini));localStorage.setItem(key('folded'),folded.join('|'))}catch{/* Session only */}},[dark,mini,folded])
 useEffect(()=>{
 function shortcut(e:KeyboardEvent){if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!document.querySelector('dialog[open]')){e.preventDefault();open('Search workspace')}}
 window.addEventListener('keydown',shortcut)
 return ()=>window.removeEventListener('keydown',shortcut)
 },[])
 useEffect(()=>{document.title=here.title+' · AegisRange';document.documentElement.scrollTop=0},[here.title])
 function nav(compact:boolean){
 return <nav aria-label="Main">{groups.map(([group,links])=>{
 const expanded=compact||group===here.group||!folded.includes(group)
 return <div key={group}>{!compact&&group!=='Workspace'&&<button className="subnav" aria-expanded={expanded} onClick={()=>fold(expanded?[...folded.filter(k=>k!==group),group]:folded.filter(k=>k!==group))} disabled={group===here.group}>{group}<ChevronDown size={12}/></button>}
 {expanded&&links.map(([to,Icon,title])=><NavLink key={to} to={to} end={to!==here.to} aria-current={to===here.to?'page':undefined} className={to===here.to?'active':''} title={title} aria-label={title} onClick={dismiss}><Icon size={17}/>{!compact&&title}</NavLink>)}</div>})}</nav>
 }
 const found=entries.filter(e=>(e.group+' '+e.title).toLowerCase().includes(query.trim().toLowerCase()))
 const collapseLabel=mini?'Expand sidebar':'Collapse sidebar'
 const theme=dark?'Use light theme':'Use dark theme'
 return <div className={'shell'+(mini?' mini':'')} data-theme={dark?'dark':'light'}>
 <a className="skip" href="#content" onClick={e=>{if(demo){e.preventDefault();document.getElementById('content')?.focus()}}}>Skip to content</a>
 <aside className="rail"><Link className="brand" to="/" aria-label="AegisRange home"><svg aria-hidden="true" width="32" viewBox="0 0 40 44" xmlns="http://www.w3.org/2000/svg"><path fill="#087d79" d="M20 1 39 8v12Q39 33 20 43 1 33 1 20V8Z"/><path fill="#15b6ab" d="M20 1 39 8v12Q39 33 20 43V33L32 23V12L20 8Z"/><path fill="#fff" d="M7 26 18 10h4l11 16-5 3-8-13-5 8h7l3 5H11Z"/></svg>{!mini&&<span>Aegis<b>Range</b></span>}</Link>
 {nav(mini)}<Link className="version" to="/project"><Layers size={15}/>{!mini&&workspace+' · v0.13.0'}</Link></aside>
 <div className="stage">
 <header><button className="icon desktop" aria-label={collapseLabel} onClick={()=>collapse(!mini)}><PanelLeft/></button>
 <button className="icon mobile" aria-label="Open navigation" onClick={()=>open('Navigation')}><Menu/></button>
 <div className="crumb"><Link to="/">{workspace}</Link><ChevronRight size={14}/><strong>{here.title}</strong></div>
 <button className="finder" aria-label="Search workspace" onClick={()=>open('Search workspace')}><Search/><span>Find a page</span><kbd>Ctrl K</kbd></button>
 {demo?<button className="health" data-ok="true" onClick={()=>open('About this demo')}><i/>Demo ready</button>:<Health/>}<button className="icon" onClick={()=>toggle(!dark)} aria-label={theme}>{dark?<Sun/>:<Moon/>}</button></header>
 {panel&&<Modal title={panel} close={dismiss}>{demo&&panel==='About this demo'?<DemoInfo/>:panel==='Navigation'?nav(false):<><input autoFocus type="search" value={query} placeholder="Search pages or sections" aria-label="Search pages" onChange={e=>search(e.target.value)} onKeyDown={e=>{if(e.key==='Enter')e.currentTarget.nextElementSibling?.querySelector('a')?.click()}}/><nav>{found.map(({to,title,Icon,group})=><Link to={to} onClick={dismiss} key={to}><Icon size={16}/>{title}<small>{group}</small></Link>)}{!found.length&&<p>No matching pages.</p>}</nav></>}</Modal>}
 <main id="content" tabIndex={-1}><Pending/><Suspense fallback={<div className="pending" role="status"><img src={mark} alt=""/>Loading workspace…</div>}>
 <Routes><Route path="/endpoint" element={<Endpoint/>}/><Route path="/investigator/:id?" element={<Investigator/>}/><Route path="/forensics/:id?" element={<Forensics/>}/><Route path="/benchmarks/:id?" element={<Benchmark/>}/><Route path="/analytics" element={<Analytics/>}/><Route path="/soc/:page?/:id?" element={<SOC/>}/><Route path="/experiments/:page?/:id?" element={<Experiments/>}/><Route path="/protection" element={<Protection/>}/><Route path="/agent" element={<Agent/>}/><Route path="/lab" element={<Lab/>}/><Route path="/" element={<Overview/>}/><Route path="/status" element={demo?<><h1>System status</h1><DemoInfo/><p>Static workspace · SHA-256 checked on data load · Local connections disabled</p></>:<SystemStatus/>}/><Route path="/project" element={<Project/>}/><Route path="*" element={<Navigate to="/" replace/>}/>
 <Route path="/reports" element={<Reports/>}/><Route path="/settings" element={<><h1>Settings</h1>{demo&&<DemoInfo/>}<article><h3>Workspace preferences</h3><p>Saved in this browser on this device.</p><div className="labrow"><button onClick={()=>toggle(!dark)}>{dark?'Light':'Dark'} theme</button><button onClick={()=>collapse(!mini)}>{collapseLabel} on desktop</button><button onClick={()=>fold([])}>Expand all groups</button></div></article><article><h3>Endpoint privacy</h3><p>Collection requires separate local authorization. Inspect the current session and storage controls in <Link to="/endpoint">Endpoint Security</Link>.</p></article></>}/></Routes></Suspense></main></div></div>
}
