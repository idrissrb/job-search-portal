import { Link } from 'react-router'

export default function NotFoundPage() {
  return (
    <section className="py-16 text-center">
      <h1 className="font-display text-5xl text-forest">Page introuvable</h1>
      <p className="mt-3 text-muted">Cette adresse n'existe pas sur le portail.</p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-lg border-2 border-ink bg-sun px-5 py-2.5 font-semibold shadow-brutal-sm"
      >
        Retour aux offres
      </Link>
    </section>
  )
}
