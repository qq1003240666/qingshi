import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'
import Viewer from './Viewer.jsx'
import Verifier from './Verifier.jsx'

function App() {
  const params = new URLSearchParams(window.location.search);
  const isVerify = params.get('mode') === 'verify';
  return isVerify ? <Verifier /> : <Viewer />;
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
