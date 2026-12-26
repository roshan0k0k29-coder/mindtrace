import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthProvider'
import { useAuth } from './context/useAuth'
import AppShell from './layouts/AppShell'

const AuthPage = lazy(() => import('./pages/AuthPage'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const EntityList = lazy(() => import('./pages/EntityPages').then((module) => ({ default: module.EntityList })))
const EntityDetail = lazy(() => import('./pages/EntityPages').then((module) => ({ default: module.EntityDetail })))
const MessageViewer = lazy(() => import('./pages/EntityPages').then((module) => ({ default: module.MessageViewer })))
const SentimentPage = lazy(() => import('./pages/EntityPages').then((module) => ({ default: module.SentimentPage })))

function Protected({ children }) {
  const { user } = useAuth()
  return user ? children : <Navigate to="/login" replace />
}

function AppRoutes() {
  return (
    <Suspense fallback={<div className="loading-screen"><span className="loading-spinner" />Loading your workspace…</div>}>
      <Routes>
        <Route path="/login" element={<AuthPage />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
        <Route
          path="/"
          element={
            <Protected>
              <AppShell />
            </Protected>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="sentiment" element={<SentimentPage />} />
          <Route path=":entity/:recordId/messages" element={<MessageViewer />} />
          <Route path=":entity/:recordId" element={<EntityDetail />} />
          <Route path=":entity" element={<EntityList />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
