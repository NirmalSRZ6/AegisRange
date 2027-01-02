import {base} from './provider'
import {localFetch} from './pending'
export type Config={id:string;version:number;name:string;available:boolean;description:string}
export type Decision={id:string;run_id:string;step_id:string;tool:string;environment_id:string;environment_name:string;profile:string;source:string;classification:string;scenario:string|null;decision:string;original:string|null;reason:string;outcome:string;duration_ms:number|null;policy_version:number|null;created_at:string}
export type Check={state:string;checked_at:string;last_success:string|null;reason:string;duration_ms:number|null;version:number|null}
export type Audit={id:string;created_at:string;event:string}

export async function protection<T>(path:string,signal:AbortSignal):Promise<T>{
  const r=await localFetch(base+'protection/'+path,{signal:AbortSignal.any([signal,AbortSignal.timeout(12000)])})
  if(!r.ok)throw Error(r.status===422?'Check the filter values.':'Could not load protection data.')
  return r.json()
}
