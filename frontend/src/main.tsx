import {createRoot} from 'react-dom/client'
import {demo} from './provider'
import {BrowserRouter,HashRouter} from 'react-router-dom'
import App from './App'
import './lab.css'
import './agent.css'
import './protection.css'
import './research.css'
import './styles.css'
import './dashboard.css'

const Router=demo?HashRouter:BrowserRouter
createRoot(document.getElementById('root')!).render(<Router><App/></Router>)
