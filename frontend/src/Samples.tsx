import {useState} from 'react'
import {api,download} from './research'
export default function Samples(){
 const [error,fail]=useState('')
 async function save(name:string){
  fail('')
  try{
   if(name.endsWith('.json'))return download(await api(name.split('.')[0]),name.split('.')[0])
   const raw=(await api<Record<string,string>>('reports'))[name]
   const blob=new Blob([Uint8Array.from(atob(raw),c=>c.charCodeAt(0))],{type:name.endsWith('.pdf')?'application/pdf':'text/csv'})
   const a=document.createElement('a')
   a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
  }catch{fail('Could not verify report. Reload and try again.')}
 }
 return <article><h3>Sanitized sample reports</h3><p>Recorded paired pilot, forensic timeline and cited investigation. CSV includes all benchmark trials.</p>
 <div className="labrow">{['benchmark.pdf','forensics.pdf','investigation.pdf','benchmark.csv','research.json','manifest.json'].map(name=><button key={name} onClick={()=>save(name)}>{name}</button>)}</div>{error&&<p role="alert">{error}</p>}</article>
}
