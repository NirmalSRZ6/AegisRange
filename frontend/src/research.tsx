import {base} from './provider'
import {localFetch} from './pending'
import './research.css'
export const root=base+''
export async function api<T>(path:string,body?:object|null):Promise<T>{
 const r=await localFetch(root+path,{signal:AbortSignal.timeout(30000),...(body===undefined?{}:{method:'POST',headers:{'X-Aegis-Agent':'1','Content-Type':'application/json'},body:body?JSON.stringify(body):undefined})}).catch(()=>{throw Error('Backend disconnected. Check the local service.')})
 const value=await r.json()
 if(!r.ok)throw Error(value.error||'Request failed')
 return value
}
export function when(s:string){return new Date(s).toLocaleString()}
export function download(data:unknown,name:string){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
export function Pager({offset,move,count,size=20}:{offset:number;move:(n:number)=>void;count:number;size?:number}){
 return <div className="labrow pager"><button disabled={!offset} onClick={()=>move(offset-size)}>Previous</button>Page {1+offset/size}<button disabled={count<size} onClick={()=>move(offset+size)}>Next</button></div>
}
