import {it,expect,vi,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

const show=(path:string)=>render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>)
const cases=[{id:'SCN-024',title:'Invalid requests',category:'Behaviour',description:'Check keys',capability:'fixture',modes:['fixture']}]
function mock(data:Record<string,unknown>){
 const fn=vi.fn(async (url:string)=>Response.json(data[url.split('/api/v1/')[1]]??null))
 vi.stubGlobal('fetch',fn)
 return fn
}
afterEach(()=>{cleanup();vi.unstubAllGlobals()})
it('filters scenarios and disables an unsupported mode',async()=>{
 mock({scenarios:cases,'simulations?offset=0':{items:[],more:false}})
 show('/experiments')
 const search=await screen.findByLabelText('Search scenarios')
 expect(await screen.findByText('Invalid requests')).toBeVisible()
 fireEvent.change(search,{target:{value:'unrelated'}})
 expect(screen.getByText('0 scenarios')).toBeVisible()
 fireEvent.change(search,{target:{value:'024'}})
 fireEvent.click(screen.getByText(/Configure SCN-024/))
 fireEvent.change(await screen.findByLabelText('Mode'),{target:{value:'protected'}})
 expect(screen.getByText('Create experiment')).toBeDisabled()
})
it('pages experiment history and opens actual outcomes',async()=>{
 const row={id:'e',config:{scenario:'SCN-024',mode:'fixture',repetitions:1},status:'COMPLETED',created:'2026-01-01'}
 mock({scenarios:cases,'experiments?offset=0':Array.from({length:20},(_,i)=>({...row,id:String(i)})),'experiments?offset=20':[row],'experiments/e':{...row,trials:[{id:'a',verdict:'PREVENTED'}]}})
 show('/experiments/history')
 await screen.findAllByText('COMPLETED')
 fireEvent.click(screen.getByText('Next'))
 await screen.findByText('Page 2')
 await vi.waitFor(()=>expect(screen.getAllByText('COMPLETED')).toHaveLength(1))
 fireEvent.click(screen.getByText(/SCN-024 ·/))
 expect(await screen.findByText(/Trial 1 · PREVENTED/)).toBeVisible()
})
it('loads evidence and pauses the stream',async()=>{
 vi.stubGlobal('WebSocket',class{close(){return}})
 mock({events:[],'events?offset=0':[{uid:'event',cursor:4,category:'operation',mode:'fixture',correlation:'x',extra:{key:'SYN-0004'}}]})
 show('/soc/events')
 fireEvent.click(await screen.findByText('Inspect #4'))
 expect(screen.getByText('Follow correlation')).toHaveAttribute('href','/soc/events/x')
 fireEvent.click(screen.getByText('Pause'))
 expect(screen.getByText('Paused')).toBeVisible()
})
it('links an alert to investigation and shows an ordered timeline query',async()=>{
 vi.stubGlobal('WebSocket',class{close(){return}})
 const row={id:'a',correlation:'x',title:'Review request',evidence:[4],status:'NEW',incident:'i',notes:[],alerts:[]}
 const fn=mock({events:[],'soc/alerts?offset=0':[row],'soc/alerts/a':row,'soc/incidents/i':{...row,id:'i',status:'OPEN',alerts:[row]},'events?offset=0&correlation=x&timeline=true':[]})
 show('/soc/alerts')
 fireEvent.click(await screen.findByText('Review request'))
 fireEvent.click(await screen.findByText('Open incident'))
 expect(await screen.findByText('Mark INVESTIGATING')).toBeVisible()
 expect(screen.getByText('Incident Timeline')).toBeVisible()
 expect(fn.mock.calls.some(([url])=>url.includes('correlation=x&timeline=true'))).toBe(true)
})
it('renders model progress and dataset statistics without inventing an active model',async()=>{
 const dataset={origin:'fixture',version:'v1',independent_runs:10,unique_vectors:10,leakage:'PASSED',splits:{train:{count:7,positive:0}}}
 mock({'ml/evaluations?offset=0':[],'ml/models?offset=0':[{id:'1',status:'FITTING',info:{}},{id:'2',status:'FROZEN',info:{dataset,behaviour:{features:['a'],threshold:.3,trees:12},size:2,duration_ms:1}}]})
 show('/analytics')
 expect(await screen.findByText('Cancel training')).toBeVisible()
 expect(screen.getByText(/10 independent runs/)).toBeVisible()
 expect(screen.getByText(/No active model/)).toBeVisible()
 fireEvent.click(screen.getByText('Evaluations'))
 expect(await screen.findByText(/No evaluations/)).toBeVisible()
})
it('reports model service failure',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new TypeError()))
 show('/analytics')
 expect(await screen.findByRole('alert')).toHaveTextContent('disconnected')
})

it('filters the visible history and refreshes without requesting scenarios',async()=>{
 const fn=mock({'experiments?offset=0':[{id:'run42',config:{scenario:'SCN-024',mode:'fixture',profile:'P0',seed:91},status:'COMPLETED',created:'2026-01-01'}]})
 show('/experiments/history')
 expect(await screen.findByText('Run run42')).toBeVisible()
 const field=screen.getByLabelText('Filter this page')
 fireEvent.change(field,{target:{value:'missing'}})
 expect(screen.queryByText('Run run42')).toBeNull()
 fireEvent.change(field,{target:{value:'91'}})
 expect(screen.getByText('Run run42')).toBeVisible()
 fireEvent.click(screen.getByText('Refresh history'))
 expect(fn.mock.calls.filter(([url])=>url.includes('/experiments?'))).toHaveLength(2)
 expect(fn.mock.calls.some(([url])=>url.endsWith('/scenarios'))).toBe(false)
})
