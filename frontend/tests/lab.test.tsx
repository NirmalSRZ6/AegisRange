import {it,vi,expect,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup,waitFor} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

const limits={page_size:50,resources:200,snapshots:5,name_length:64,description_length:300}
const env={id:'env',name:'Study A',description:'Isolated trial',size:'SMALL',seed:2028,version:2,count:30,snapshot_count:0,target:30,state:'READY',limits}
const row={id:'id',key:'SYN-0001',title:'Review memo',classification:'INTERNAL',kind:'document',permission:'staff',content:'Synthetic text'}
const snapshot={id:'copy',version:2,count:30,digest:'verified-digest',generator:'g',created_at:'2026-01-01T00:00:00Z'}
function fixture(initial='READY'){
  let state=initial
  let hasCopy=false
  const posts:string[]=[]
  const mock=vi.fn(async (url:string,options:RequestInit)=>{
    const path=url.split('/simulations')[1]
    if(options.method==='POST'){
      posts.push(path)
      if(path==='/env/snapshots')hasCopy=true
      state=({'':'CREATED','/env/start':'RUNNING','/env/stop':'STOPPED','/env/archive':'ARCHIVED','/env/reset':'READY','/env/snapshots/copy/restore':'READY'} as Record<string,string>)[path]??state
      env.version++
      return Response.json({...env,state})
    }
    if(path==='/limits')return Response.json(limits)
    if(path.endsWith('/verify'))return Response.json({valid:true,digest:snapshot.digest})
    const items=path.startsWith('?')?(state?[{...env,state}]:[]):path.includes('/snapshots')?(hasCopy?[snapshot]:[]):path.includes('classification=PUBLIC')?[]:[row]
    return Response.json({items,more:false})
  })
  vi.stubGlobal('fetch',mock)
  return {mock,posts}
}
const show=(path='/lab')=>render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>)
const btn=(name:string)=>screen.getByRole('button',{name})
const click=(name:string)=>fireEvent.click(btn(name))
const enabled=async(name:string)=>waitFor(()=>expect(btn(name)).toBeEnabled())
afterEach(()=>{cleanup();vi.unstubAllGlobals();vi.restoreAllMocks();env.version=2})
it('navigates to an empty lab and validates a custom submission',async()=>{
  const {mock}=fixture('')
  show('/')
  fireEvent.click(screen.getByText('Simulation Lab'))
  expect(await screen.findByText('No environments yet')).toBeVisible()
  click('New environment')
  const name=screen.getByLabelText('Name')
  fireEvent.change(name,{target:{value:'../escape'}})
  expect(btn('Create environment')).toBeDisabled()
  fireEvent.change(name,{target:{value:'Study A'}})
  fireEvent.change(screen.getByLabelText('Dataset size'),{target:{value:'CUSTOM'}})
  const count=screen.getByLabelText('Resource count')
  fireEvent.change(count,{target:{value:'201'}})
  expect(count).toBeInvalid()
  fireEvent.change(count,{target:{value:'15'}})
  click('Create environment')
  expect(await screen.findByText('CREATED')).toBeVisible()
  const writes=mock.mock.calls.filter(([,o])=>o.method==='POST')
  expect(writes).toHaveLength(1)
  expect(JSON.parse(String(writes[0][1].body))).toMatchObject({name:'Study A',size:'CUSTOM',seed:2028,count:15})
  expect(btn('Start')).toBeDisabled()
})
it('lists environments and updates valid controls during start and stop',async()=>{
  const {posts}=fixture()
  show()
  expect(await screen.findByText('Isolated trial')).toBeVisible()
  expect(btn('Initialize')).toBeDisabled()
  await enabled('Start')
  click('Start')
  await enabled('Stop')
  expect(btn('Reset')).toBeDisabled()
  expect(screen.getByText('RUNNING')).toBeVisible()
  click('Stop')
  await enabled('Start')
  expect(screen.getByText('STOPPED')).toBeVisible()
  expect(posts).toEqual(['/env/start','/env/stop'])
})
it('cancels reset and archive and freezes controls after confirmed archive',async()=>{
  const {posts}=fixture()
  const confirm=vi.spyOn(window,'confirm').mockReturnValue(false)
  show()
  await enabled('Reset')
  click('Reset');click('Archive')
  expect(posts).toHaveLength(0)
  confirm.mockReturnValue(true)
  click('Reset')
  await enabled('Archive')
  click('Archive')
  expect(await screen.findByText('ARCHIVED')).toBeVisible()
  expect(posts).toEqual(['/env/reset','/env/archive'])
  expect(btn('Start')).toBeDisabled()
})
it('creates, verifies and confirms a snapshot restore',async()=>{
  const {posts}=fixture()
  const confirm=vi.spyOn(window,'confirm').mockReturnValue(false)
  show()
  await enabled('Snapshots')
  click('Snapshots')
  await enabled('Create snapshot')
  click('Create snapshot')
  await enabled('Verify integrity')
  click('Verify integrity')
  expect(await screen.findByText(/Integrity verified/)).toBeVisible()
  click('Restore')
  expect(posts).toEqual(['/env/snapshots'])
  confirm.mockReturnValue(true)
  click('Restore')
  await waitFor(()=>expect(posts.at(-1)).toBe('/env/snapshots/copy/restore'))
})
it('filters resource pages and renders an empty match',async()=>{
  const {mock}=fixture()
  show()
  await screen.findByText(/Review memo/)
  fireEvent.change(screen.getByLabelText('Classification'),{target:{value:'PUBLIC'}})
  expect(await screen.findByText('No resources found.')).toBeVisible()
  expect(mock.mock.calls.at(-1)?.[0]).toContain('classification=PUBLIC')
})
it('shows loading and allows retry after a connection failure',async()=>{
  const {mock}=fixture()
  mock.mockRejectedValueOnce(new TypeError())
  show()
  expect(screen.getByRole('status')).toBeVisible()
  expect(await screen.findByRole('alert')).toHaveTextContent('Backend disconnected')
  click('Refresh environments')
  expect(await screen.findByText('Isolated trial')).toBeVisible()
})
