export async function sha(raw:string){
 const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw))
 return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('')
}
