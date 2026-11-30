import { Link } from 'react-router'

export default function NotFoundPage() {
  return (
    <section className="px-4 py-16 text-center">
      <h1 className="text-4xl font-semibold">Page introuvable</h1>
      <p className="mt-3 text-muted">Cette adresse n'existe pas sur le portail.</p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-full bg-ink px-5 py-2.5 font-semibold text-white"
      >
        Retour aux offres
      </Link>
    </section>
  )
}
