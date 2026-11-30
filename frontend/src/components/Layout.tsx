import { NavLink, Outlet } from 'react-router'

const navLink = ({ isActive }: { isActive: boolean }) =>
  [
    'rounded-lg border-2 border-ink px-4 py-1.5 text-sm font-semibold transition-all',
    isActive
      ? 'bg-lavender shadow-brutal-sm'
      : 'border-transparent hover:border-ink hover:bg-white hover:shadow-brutal-sm',
  ].join(' ')

/** Header + page content + footer, shared by every page. */
export default function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b-2 border-ink bg-paper">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <NavLink to="/" className="font-display text-xl tracking-tight text-ink">
            Portail<span className="text-forest">Emploi</span>
          </NavLink>
          <nav className="flex gap-2" aria-label="Navigation principale">
            <NavLink to="/" end className={navLink}>
              Offres
            </NavLink>
            <NavLink to="/stats" className={navLink}>
              Statistiques
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
        <Outlet />
      </main>

      <footer className="border-t-2 border-ink">
        <div className="mx-auto max-w-6xl px-4 py-5 text-sm text-muted sm:px-6">
          Offres réunies depuis Keejob, Farojob et Tanitjobs, classées par domaine par un modèle de machine learning.
          Projet étudiant RT4 2026/2027.
        </div>
      </footer>
    </div>
  )
}
