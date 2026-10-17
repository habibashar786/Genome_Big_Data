import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { MotionPreferencesProvider } from './v2/MotionPreferences.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <MotionPreferencesProvider>
      <App />
    </MotionPreferencesProvider>
  </StrictMode>,
)
