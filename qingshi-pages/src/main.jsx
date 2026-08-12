import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'
import Viewer from './Viewer.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Viewer />
  </StrictMode>,
)
