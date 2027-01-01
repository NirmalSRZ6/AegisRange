import {it,vi,expect,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup,waitFor} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

afterEach(()=>{cleanup();vi.unstubAllGlobals()})
const stamp='2026-12-29T00:00:00Z'
function home(state:string){
  const mock=vi.fn(async(url:string)=>{
    if(url.includes('/simulations'))return Response.json({items:[{id:'one',name:'Trial'}],more:false})
    if(url.endsWith('/status'))return Response.json({state,last_success:state==='connected'?stamp:null,reason:'Preview state'})
    if(url.endsWith('/configurations'))return Response.json([{id:'permission',name:'Permissions',version:1,available:state==='connected',description:'Catalog only'}])
    if(url.includes('/audit?'))return Response.json([{id:'audit-id',event:'EVALUATED',created_at:stamp}])
    return Response.json([{id:'decision-id',step_id:'invocation',run_id:'12345678-1234-1234-1234-123456789012',decision:'DENY',outcome:'BLOCKED',classification:'CONFIDENTIAL',reason:'Role restricted',tool:'get_financial_summary',scenario:'operations',created_at:stamp}])
  })
  vi.stubGlobal('fetch',mock)
  render(<MemoryRouter initialEntries={['/protection']}><App/></MemoryRouter>)
  return mock
}
it.each(['connected','disconnected','unconfigured','unsupported','degraded'])('reports %s and capability availability',async state=>{
  home(state)
  expect(await screen.findByText(state)).toBeVisible()
  expect(screen.getByText(state==='connected'?'Available':'Unavailable')).toBeVisible()
  expect(screen.getByText(/redaction are unavailable/)).toBeVisible()
})
it('opens correlated events and filters history',async()=>{
  const mock=home('connected')
  fireEvent.click(await screen.findByText('Decision details'))
  expect(await screen.findByText(/audit-id/)).toBeVisible()
  fireEvent.click(screen.getByText('Filter to run'))
  fireEvent.change(screen.getByRole('combobox',{name:'Decision'}),{target:{value:'DENY'}})
  fireEvent.change(screen.getByRole('searchbox'),{target:{value:'financial'}})
  await waitFor(()=>expect(mock.mock.calls.some(([url])=>url.includes('decision=DENY')&&url.includes('run_id=')&&url.includes('q=financial'))).toBe(true))
  expect(screen.getByText('Role restricted')).toBeVisible()
})
it('validates a run filter before requesting records',async()=>{
  home('connected')
  fireEvent.change(screen.getByLabelText('Run ID'),{target:{value:'invalid'}})
  expect(await screen.findByRole('alert')).toHaveTextContent('complete run UUID')
})
