import {useEffect,useRef,useState,type ReactNode} from 'react'
import {ArrowUpDown,Check,Copy,Search,X} from 'lucide-react'
export function Modal({title,close,children,side=false}:{title:string;close:()=>void;children:ReactNode;side?:boolean}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{const el=ref.current;if(!el)return
 const previous=document.activeElement as HTMLElement
 if(el.showModal)el.showModal();else el.setAttribute('open','')
 return ()=>{el.close?.();previous?.focus()}},[])
 return <dialog ref={ref} aria-label={title} className={side?'sidepanel':''} onCancel={e=>{e.preventDefault();close()}}><div className="labrow between"><h3>{title}</h3><button aria-label="Close details" onClick={close}><X size={16}/></button></div>{children}</dialog>
}
export function CopyValue({value}:{value:string}){
 const [label,set]=useState('Copy')
 return <button className="copy" aria-label={'Copy '+value} title={value} onClick={async()=>{try{await navigator.clipboard.writeText(value);set('Copied')}catch{set('Copy unavailable')}}}>{label==='Copied'?<Check/>:<Copy/>}<span aria-live="polite">{label}</span></button>
}
export function Badge({value}:{value:string}){return <span className="tag" data-tone={value?.toLowerCase()}>{value?.replaceAll('_',' ')}</span>}
export function Bars({data,label}:{data:Record<string,number>;label:string}){
 const max=Math.max(1,...Object.values(data))
 return <section aria-label={label} className="bars">{Object.entries(data).map(([k,n])=><div className="barline" key={k} title={k+' · '+n}><span>{k}</span><div className="track"><span style={{width:n/max*100+'%'}}/></div><b>{n}</b></div>)}{!Object.keys(data).length&&<p>No observations in this range.</p>}</section>
}
export type Column<T>={name:string;value:(row:T)=>string|number;cell?:(row:T)=>ReactNode}
export function Grid<T>({name,rows,cols,identity,action}:{name:string;rows:T[];cols:Column<T>[];identity:(row:T)=>string;action?:(row:T)=>ReactNode}){
 const [query,search]=useState(''),[sort,order]=useState(''),[desc,reverse]=useState(false),[hidden,hide]=useState<string[]>([]),[dense,compact]=useState(false)
 const visible=cols.filter(c=>!hidden.includes(c.name)),sorted=cols.find(c=>c.name===sort)
 const items=rows.filter(r=>cols.some(c=>String(c.value(r)).toLowerCase().includes(query.toLowerCase())))
 if(sorted)items.sort((a,b)=>String(sorted.value(a)).localeCompare(String(sorted.value(b)),undefined,{numeric:true})*(desc?-1:1))
 return <div className="datagrid"><div className="labrow"><label className="quick"><Search size={15}/><input type="search" aria-label={'Filter '+name} placeholder="Filter this page" value={query} onChange={e=>search(e.target.value)}/></label>
 <span>{items.length} of {rows.length} rows</span><button aria-pressed={dense} onClick={()=>compact(!dense)}>Compact</button><details><summary>Columns</summary>{cols.map(c=><label key={c.name}><input type="checkbox" disabled={visible.length===1&&visible[0]===c} checked={!hidden.includes(c.name)} onChange={e=>hide(e.target.checked?hidden.filter(k=>k!==c.name):[...hidden,c.name])}/>{c.name}</label>)}</details></div>
 <p className="scrollHint">Scroll across the table to see more columns.</p>
 <div className="scroll" tabIndex={0} role="region" aria-label={name}><table className={dense?'dense':''}><thead><tr>{visible.map(c=><th key={c.name} aria-sort={sort===c.name?desc?'descending':'ascending':'none'}><button onClick={()=>{order(c.name);reverse(sort===c.name&&!desc)}}>{c.name}<ArrowUpDown size={12}/></button></th>)}{action&&<th>Details</th>}</tr></thead><tbody>
 {items.map(r=><tr key={identity(r)}>{visible.map(c=><td key={c.name}>{c.cell?c.cell(r):c.value(r)}</td>)}{action&&<td>{action(r)}</td>}</tr>)}</tbody></table></div>
 {!items.length&&<p>No matching rows on this page.</p>}</div>
}
