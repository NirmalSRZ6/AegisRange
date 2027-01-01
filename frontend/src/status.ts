export interface Status {
  backend:'available'
  database:'ready'|'unavailable'
  version:string
  phase:13
  timestamp:string
}

export async function getStatus(signal:AbortSignal):Promise<Status|null>{
  const response=await fetch(import.meta.env.VITE_API+'/api/v1/system/status',{signal})
  if(!response.ok) throw Error('API error')
  if(response.status===204) return null
  const s=await response.json()
  if(s?.backend!=='available'|| !['ready','unavailable'].includes(s.database) ||
    typeof s.version!=='string'||!s.version||s.phase!==13||typeof s.timestamp!=='string'||isNaN(Date.parse(s.timestamp))) throw Error('Invalid response')
  return s
}
