export const demo=false
export const base=import.meta.env.VITE_API+'/api/v1/'
export function transport(url:string,options:RequestInit){return fetch(url,options)}
