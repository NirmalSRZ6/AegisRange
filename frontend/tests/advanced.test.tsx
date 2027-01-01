import {it,expect,vi,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

const id='b52fadfc-8236-49bc-890b-e199172b550b'
const card={id,mode:'protected',integrity:'VERIFIED',created:'2026-12-12'}
function show(path:string,rows:Record<string,unknown>){
 const fn=vi.fn(async (url:string)=>Response.json(rows[url.split('/api/v1/')[1]]??null))
 vi.stubGlobal('fetch',fn)
 render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>)
 return fn
}
afterEach(()=>{cleanup();vi.unstubAllGlobals()})
it('compares measured trials with unavailable rates and provides report links',async()=>{
 const suite={id,status:'COMPLETED',spec:{scenarios:['one'],profiles:['P1'],seed:10},trials:[{id:'t',scenario:'one',position:1,profile:'P1',status:'FAILED',result:{error:'Unavailable'}}],summary:{groups:{P1:{scheduled:1,origin:'protected',rates:{prevention:{n:0,count:0,rate:null}},times:{},detectors:{}}},pairs:{}}}
 show('/benchmarks/'+id,{'benchmarks?offset=0':[suite],['benchmarks/'+id]:suite,scenarios:[],'simulations?offset=0':{items:[],more:false}})
 expect(await screen.findByText('Defence Comparison')).toBeVisible()
 expect(screen.getByText('Research Results')).toBeVisible()
 expect(screen.getByText(/prevention · 0\/0 · N\/A/)).toBeVisible()
 expect(screen.getByText('Unavailable')).toBeVisible()
 for(const k of ['PDF','CSV','JSON'])expect(screen.getByText('Export '+k).getAttribute('href')).toContain('/export/'+k.toLowerCase())
})
it('reconstructs a preserved timeline without issuing playback requests',async()=>{
 const rows=['operation','policy'].map((kind,i)=>({kind,occurred:'2026-01-01',id:'ev'+i,data:{action:kind},source:'gateway'}))
 const fn=show('/forensics/'+id,{['evidence/'+id+'/view']:{...card,items:rows,manifest:{gaps:[]}},['evidence/'+id+'/custody?offset=0']:[],['evidence/'+id+'/verify']:{status:'MODIFIED'}})
 await screen.findByText('Incident Reconstruction')
 await vi.waitFor(()=>expect(fn).toHaveBeenCalledTimes(2))
 fireEvent.click(screen.getByText('Jump to policy'))
 expect(screen.getByLabelText('Timeline · 2 of 2')).toHaveValue('1')
 expect(fn).toHaveBeenCalledTimes(2)
 fireEvent.click(screen.getByText('Verify collection'))
 expect(await screen.findByText('Collection · MODIFIED')).toBeVisible()
 expect(screen.getByText('Download ZIP').getAttribute('href')).toContain('/export/zip')
})
it('shows offline state and escapes historical text while linking the exact source',async()=>{
 const message={id:'a',collection:id,question:'<script>bad()</script>',status:'COMPLETED',duration_ms:1234,answer:{scope:1,claims:[{id:'event',ref:'E1',field:'decision',value:'DENY'}]}}
 show('/investigator/'+id,{['evidence/'+id+'/view']:card,'agent/status':{service:'offline',available:false},['investigator?collection='+id+'&offset=0']:[message]})
 expect(await screen.findByText(message.question)).toBeVisible()
 expect(document.querySelector('article script')).toBeNull()
 expect(screen.getByText(/Model unavailable/)).toBeVisible()
 expect(screen.getByText('Open evidence E1')).toHaveAttribute('href','/forensics/'+id+'?item=event')
 expect(screen.getByText('Ask local model')).toBeDisabled()
})
it('distinguishes absent collections from unavailable service',async()=>{
 show('/investigator',{'soc/incidents?offset=0':[],'evidence?offset=0':[]})
 expect(await screen.findByText(/No collections on this page/)).toBeVisible()
 expect(screen.getByText('Collect evidence')).toHaveAttribute('href','/forensics')
})
it('does not submit an unverified collection and surfaces failed requests',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new TypeError()))
 render(<MemoryRouter initialEntries={['/investigator/'+id]}><App/></MemoryRouter>)
 fireEvent.change(screen.getByLabelText('Question'),{target:{value:'Which key?'}})
 expect(await screen.findByRole('alert')).toHaveTextContent('disconnected')
 expect(screen.getByText('Ask local model')).toBeDisabled()
})
