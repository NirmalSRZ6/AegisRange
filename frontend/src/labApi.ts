import {base} from './provider'
import {localFetch} from './pending'
export type State='CREATED'|'READY'|'RUNNING'|'STOPPED'|'ARCHIVED'
export type Limits={resources:number; snapshots:number; page_size:number; name_length:number;description_length:number}
export type Environment={
  id:string; name:string; description:string; state:State; size:string; seed:number
  count:number; snapshot_count:number; target:number; version:number; generator:string; configuration:string
  digest:string|null; created_at:string; updated_at:string; limits:Limits
}
export type Item={id:string;key:string;title:string;classification:string;content:string;permission:string;kind:string}
export type Snapshot={id:string;version:number;count:number;created_at:string;digest:string;generator:string}
export type Operation={id:string;action:string;previous:State|null;state:State;outcome:string;error:string|null;created_at:string;request_id:string}
export type Page<T>={items:T[];more:boolean}
export async function request<T>(path:string,options:RequestInit={}):Promise<T>{
  const response=await localFetch(base+'simulations'+path,{
    signal:AbortSignal.timeout(12000),...options
  })
  const json=await response.json()
  if(!response.ok)throw Error(json.error || 'Request failed')
  return json
}
export const message=(e:unknown)=>e instanceof TypeError?'Backend disconnected. Check the local server.':e instanceof Error?e.message:'Request failed'
