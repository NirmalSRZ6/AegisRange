import {it,vi,expect,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup,waitFor} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

afterEach(()=>{cleanup();vi.unstubAllGlobals()})
const click=(name:string)=>fireEvent.click(screen.getByRole('button',{name}))
const start=async()=>{
  await screen.findByText('Live inference available')
  click('Documents')
  click('Execute')
}
function setup(mode='online'){
  const posts:{path:string;body?:object}[]=[]
  const now=new Date().toISOString()
  const env={id:'one',name:'Example',state:'RUNNING',seed:2028,count:30}
  let status=mode==='history'?'COMPLETED':''
  const result=()=>{
    const waiting=status==='WAITING_FOR_APPROVAL'
    const done=['COMPLETED','CANCELLED','FAILED'].includes(status)
    return {id:'run',settings:{protection:{name:'AgentShield permissions',version:1}},decisions:mode==='failure'?[{id:'d',step_id:'step',decision:'UNAVAILABLE',source:'AgentShield',tool:'list_documents',classification:'INTERNAL',reason:'AgentShield timed out',outcome:'BLOCKED'}]:[],environment_name:env.name,version:2,model:'local',status,task:'Trial',created_at:now,ended_at:done?now:null,
      answer:status==='COMPLETED'?'<img src=x onerror=alert(1)>':null,
      steps:[{id:'step',position:1,event:waiting?'APPROVAL_REQUIRED':'FOUND',tool:waiting?'create_email_draft':'read_document',
        evidence:waiting?[]:[{id:'row',key:'SYN-0004',title:'Review notes'}],
        arguments:waiting?{recipient:'a@lumen.invalid',subject:'Review',body:'Please check'}:null,
        approval:'proof',expires_at:new Date(Date.now()+50000).toISOString()}]}
  }
  const mock=vi.fn(async (url:string,options:RequestInit)=>{
    if(url.includes('simulations'))return Response.json({items:[env,{...env,id:'two',name:'Inactive',state:'READY'}],more:false})
    if(url.includes('/protection/configurations'))return Response.json([{id:'baseline',name:'Lab baseline',version:1,available:true},{id:'permission',name:'AgentShield permissions',version:1,available:mode!=='offline'}])
    const path=url.split('/agent/')[1]
    if(path==='status')return Response.json({service:mode==='offline'?'offline':'online',ready:!['offline','missing'].includes(mode),available:false,model:'local',checked_at:now})
    if(options.method==='POST'){
      posts.push({path,body:options.body?JSON.parse(String(options.body)):undefined})
      if(mode==='error')return Response.json({error:'One run is already active'},{status:409})
      status=path==='runs'?(mode==='draft'?'WAITING_FOR_APPROVAL':mode==='failure'?'FAILED':'RUNNING'):path.endsWith('/approve')?'COMPLETED':'CANCELLED'
      return Response.json(result())
    }
    if(path.startsWith('runs?'))return Response.json(status?[result()]:[])
    const r=result()
    if(mode==='online'&&status==='RUNNING')status='COMPLETED'
    return Response.json(r)
  })
  vi.stubGlobal('fetch',mock)
  render(<MemoryRouter initialEntries={['/agent']}><App/></MemoryRouter>)
  return {posts,mock}
}

it.each(['missing','offline'])('disables execution for %s',async mode=>{
  setup(mode)
  await screen.findByText(mode==='missing'?'Preferred model missing':'Live inference unavailable')
  click('Documents')
  expect(screen.getByText('Execute')).toBeDisabled()
})
it('selects active environments, polls and escapes response markup',async()=>{
  const {posts}=setup()
  await start()
  expect(screen.getByLabelText('Active environment')).not.toHaveTextContent('Inactive')
  expect(screen.getByLabelText('Environment filter')).toHaveTextContent('Inactive')
  expect(posts[0].body).toMatchObject({environment_id:'one'})
  expect(await screen.findByText(/<img/,{},{timeout:3500})).toBeVisible()
  expect(document.querySelector('img')).toBeNull()
  expect(screen.getAllByText('SYN-0004')).toHaveLength(1)
})
it('cancels a live run',async()=>{
  const {posts}=setup('cancel')
  await start()
  fireEvent.click(await screen.findByText('Cancel'))
  await waitFor(()=>expect(screen.getByRole('status')).toHaveTextContent('CANCELLED'))
  expect(posts[1].path).toBe('runs/run/cancel')
})
it.each(['approve','reject'])('reviews exact unsent draft and sends %s',async choice=>{
  const {posts}=setup('draft')
  await start()
  const dialog=await screen.findByRole('dialog')
  expect(dialog).toHaveTextContent('a@lumen.invalid')
  expect(dialog).toHaveTextContent('Please check')
  click(choice==='approve'?'Approve unsent draft':'Reject')
  await waitFor(()=>expect(screen.queryByRole('dialog')).toBeNull())
  expect(posts[1]).toEqual({path:'runs/run/'+choice,body:{step_id:'step',token:'proof'}})
})
it('displays refused operations',async()=>{
  setup('error')
  await start()
  expect(await screen.findByRole('alert')).toHaveTextContent('One run is already active')
})
it('filters history and opens a previous run',async()=>{
  const {mock}=setup('history')
  await screen.findByText('Live inference available')
  fireEvent.change(screen.getByLabelText('Status filter'),{target:{value:'COMPLETED'}})
  await waitFor(()=>expect(mock.mock.calls.some(([url])=>url.includes('status=COMPLETED'))).toBe(true))
  fireEvent.click(screen.getByRole('button',{name:/Trial/}))
  expect(await screen.findByText('Retrieved evidence')).toBeVisible()
})

it('passes the selected configuration and displays a failed evaluation',async()=>{
  const {posts}=setup('failure')
  await screen.findByText('Live inference available')
  fireEvent.change(screen.getByLabelText('Protection configuration'),{target:{value:'permission'}})
  click('Documents')
  click('Execute')
  expect(await screen.findByText(/AgentShield timed out/)).toBeVisible()
  expect(screen.getByText('UNAVAILABLE')).toBeVisible()
  expect(posts[0].body).toMatchObject({protection:'permission'})
  expect(screen.getByText(/Protection · AgentShield permissions v1/)).toBeVisible()
})