import { Route, Routes } from 'react-router'
import Layout from './components/Layout'
import NotFoundPage from './pages/NotFoundPage'
import OffersPage from './pages/OffersPage'
import StatsPage from './pages/StatsPage'

/** The two pages of the portal. FastAPI sends index.html for every URL; React picks the page here. */
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<OffersPage />} />
        <Route path="stats" element={<StatsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
