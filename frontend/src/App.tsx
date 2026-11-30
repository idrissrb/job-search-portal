import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router'
import Layout from './components/Layout'
import NotFoundPage from './pages/NotFoundPage'
import OffersPage from './pages/OffersPage'

// The statistics page (and its charting library) is only downloaded when someone opens it:
// the Offers page, the one everybody sees, stays light.
const StatsPage = lazy(() => import('./pages/StatsPage'))

/** The two pages of the portal. FastAPI sends index.html for every URL; React picks the page here. */
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<OffersPage />} />
        <Route
          path="stats"
          element={
            <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-8 text-muted sm:px-6">Chargement…</div>}>
              <StatsPage />
            </Suspense>
          }
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
