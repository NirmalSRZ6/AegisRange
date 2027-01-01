import {it,expect,vi,afterEach} from 'vitest'
import {render,screen,fireEvent,cleanup} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import {MemoryRouter} from 'react-router-dom'
import App from '../src/App'

const show=(path='/status')=>render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>)
afterEach(()=>{cleanup();vi.unstubAllGlobals();localStorage.clear()})
it('renders overview and navigates',()=>{
  show('/')
  expect(screen.getByRole('heading',{name:'Overview'})).toBeVisible()
  fireEvent.click(screen.getByText('Project information'))
  expect(screen.getByText(/Nirmal/)).toBeVisible()
})
it('persists theme',()=>{
  show('/')
  fireEvent.click(screen.getByLabelText('Use dark theme'))
  cleanup();show('/')
  expect(screen.getByLabelText('Use light theme')).toBeVisible()
})
it('checks and refreshes real fields independently',async()=>{
  const reply=(database:string)=>Response.json({database,backend:'available',version:'test-version',phase:13,timestamp:new Date().toISOString()})
  const mock=vi.fn().mockResolvedValueOnce(reply('ready')).mockResolvedValueOnce(reply('unavailable'))
  vi.stubGlobal('fetch',mock)
  show('/')
  fireEvent.click(screen.getByText('View system status'))
  expect(screen.getByRole('status')).toBeVisible()
  expect(await screen.findByText('Ready')).toBeVisible()
  expect(screen.getByText('test-version')).toBeVisible()
  fireEvent.click(screen.getByText('Refresh'))
  expect(await screen.findByText('Unavailable')).toBeVisible()
  expect(screen.getByText('Available')).toBeVisible()
  expect(mock).toHaveBeenCalledTimes(2)
})
it('reports disconnection',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new TypeError()))
  show()
  expect(await screen.findByRole('alert')).toHaveTextContent('disconnected')
})
it.each([Response.json({}),new Response(null,{status:503})])('rejects invalid or failed response %#',async response=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue(response));show()
  expect(await screen.findByRole('alert')).toHaveTextContent('API response')
})
it('handles no data',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(null,{status:204})));show()
  expect(await screen.findByText(/No status/)).toBeVisible()
})
