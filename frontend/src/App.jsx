import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import RadarPage from './pages/Radar'
import Universe from './pages/Universe'
import Studio from './pages/Studio'
import Production from './pages/Production'
import Growth from './pages/Growth'
import Media from './pages/Media'
import Schedule from './pages/Schedule'
import Analytics from './pages/Analytics'
import Settings from './pages/Settings'
import Login from './pages/Login'
import Mediakit from './pages/Mediakit'
import Wiki from './pages/Wiki'
import { AuthProvider, useAuth } from './lib/auth'

function BootSplash() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-acid/25 bg-acid/10 shadow-glow">
        <span className="h-2 w-2 animate-pulse rounded-full bg-acid" />
      </div>
      <p className="mono text-[9.5px] font-semibold tracking-[0.28em] text-acid/70">GÜVENLİ OTURUM DOĞRULANIYOR</p>
    </div>
  )
}

function Gate() {
  const { status } = useAuth()

  if (status === 'checking') return <BootSplash />
  if (status === 'signed-out') return <Login />

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="radar" element={<RadarPage />} />
        <Route path="universe" element={<Universe />} />
        <Route path="studio" element={<Studio />} />
        <Route path="production" element={<Production />} />
        <Route path="growth" element={<Growth />} />
        <Route path="media" element={<Media />} />
        <Route path="schedule" element={<Schedule />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Dashboard />} />
      </Route>
    </Routes>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/mediakit" element={<Mediakit />} />
        <Route path="/wiki" element={<Wiki />} />
        <Route path="*" element={<Gate />} />
      </Routes>
    </AuthProvider>
  )
}
