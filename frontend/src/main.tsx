import {createRoot} from 'react-dom/client'
import {BrowserRouter} from 'react-router-dom'
import App from './App'
import './lab.css'
import './agent.css'
import './protection.css'
import './research.css'
import './styles.css'
import './dashboard.css'

createRoot(document.getElementById('root')!).render(<BrowserRouter><App/></BrowserRouter>)
