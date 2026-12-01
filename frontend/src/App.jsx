import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import RadarPage from './pages/Radar'
import Universe from './pages/Universe'
import Studio from './pages/Studio'
import Media from './pages/Media'
import Schedule from './pages/Schedule'
import Analytics from './pages/Analytics'
import Settings from './pages/Settings'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="radar" element={<RadarPage />} />
        <Route path="universe" element={<Universe />} />
        <Route path="studio" element={<Studio />} />
        <Route path="media" element={<Media />} />
        <Route path="schedule" element={<Schedule />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Dashboard />} />
      </Route>
    </Routes>
  )
}
