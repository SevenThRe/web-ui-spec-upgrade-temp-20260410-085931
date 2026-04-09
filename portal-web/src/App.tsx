import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppPage } from './pages/AppPage'
import { AdminPage } from './pages/AdminPage'
import { LandingPage } from './pages/LandingPage'
import { WorkspacesPage } from './pages/WorkspacesPage'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<AppPage />} />
        <Route path="/app/tasks/:taskUid" element={<AppPage />} />
        <Route path="/workspaces" element={<WorkspacesPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
