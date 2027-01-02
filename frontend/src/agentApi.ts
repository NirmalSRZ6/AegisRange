import {base} from './provider'
import {localFetch} from './pending'
import type {Decision,Config} from './protectionApi'
import {request,type Environment,type Page} from './labApi'

export const states=['CREATED','QUEUED','RUNNING','WAITING_FOR_APPROVAL','COMPLETED','FAILED','CANCELLED','TIMED_OUT'] as const
export type Model={service:string;model:string;available:boolean;ready:boolean;checked_at:string;version:string|null}
export type Run={id:string;environment_id:string;environment_name:string;version:number;task:string;model:string;status:typeof states[number];created_at:string;ended_at:string|null;answer:string|null;error:string|null}
export type Step={id:string;position:number;event:string;tool:string|null;arguments:Record<string,unknown>|null;duration_ms:number|null;evidence:{id:string;key:string;title:string}[];approval:string|null;expires_at:string|null}
export type Detail=Run & {steps:Step[];settings?:{protection?:Config};decisions?:Decision[]}

export async function agent<T>(path:string,options:RequestInit={}):Promise<T>{
  const result=await localFetch(base+'agent/'+path,{signal:AbortSignal.timeout(15000),...options})
  const json=await result.json()
  if(!result.ok)throw Error(json.error||'Agent request failed')
  return json
}

export async function environments(signal:AbortSignal){
  const rows:Environment[]=[]
  while(rows.length<64){
    const page=await request<Page<Environment>>('?offset='+rows.length,{signal})
    rows.push(...page.items)
    if(!page.more||!page.items.length)break
  }
  return rows
}
