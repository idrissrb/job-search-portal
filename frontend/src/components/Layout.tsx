import { Search } from 'lucide-react'
import { NavLink, Outlet } from 'react-router'

const navLink = ({ isActive }: { isActive: boolean }) =>
  [
    'rounded-full px-4 py-1.5 text-sm font-medium transition-colors',
    isActive ? 'bg-white text-ink' : 'text-white/80 hover:bg-white/10 hover:text-white',
  ].join(' ')

/** Black top bar + page content + footer, shared by every page. */
export default function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-ink text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <NavLink to="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
            <span className="grid size-8 place-items-center rounded-lg bg-white text-ink">
              <Search size={18} strokeWidth={2.75} aria-hidden />
            </span>
            jobsearch
          </NavLink>
          <nav className="flex gap-1" aria-label="Navigation principale">
            <NavLink to="/" end className={navLink}>
              Offres
            </NavLink>
            <NavLink to="/stats" className={navLink}>
              Statistiques
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto max-w-7xl px-4 py-5 text-sm text-muted sm:px-6">
          Offres réunies depuis Keejob, Farojob et Tanitjobs, classées par domaine par un modèle de machine learning.
          Projet étudiant RT4 2026/2027.
        </div>
      </footer>
    </div>
  )
}
