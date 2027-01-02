import {transport,demo} from './provider'
import {useSyncExternalStore} from 'react'

const listeners = new Set<() => void>()
let count = 0
let waiting = false
let timer: number | undefined

function publish(value: boolean) {
  if (waiting === value) return
  waiting = value
  listeners.forEach(notify => notify())
}

function subscribe(notify: () => void) {
  listeners.add(notify)
  return () => { listeners.delete(notify) }
}

// Keep fast page loads and routine, short polling requests quiet.
export async function localFetch(url: string, options: RequestInit) {
  if (++count === 1) timer = window.setTimeout(() => publish(true), 250)
  try {
    return await transport(url, options)
  } finally {
    if (--count === 0) {
      window.clearTimeout(timer)
      publish(false)
    }
  }
}

export function Pending() {
  const visible = useSyncExternalStore(subscribe, () => waiting)
  return visible ? <div role="status" className="requestStatus">{demo?'Loading study…':'Waiting for the local service…'}</div> : null
}
