import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Meta } from '../api/types'

/**
 * Step 3: theme preview + a first real API call (number of offers).
 * Replaced by the real Offers page (hero, search, tiles, filters, cards) in step 5.
 */
export default function OffersPage() {
  const [meta, setMeta] = useState<Meta | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api
      .meta(controller.signal)
      .then(setMeta)
      .catch((e: Error) => {
        if (e.name !== 'AbortError') setError(e.message)
      })
    return () => controller.abort()
  }, [])

  return (
    <div className="space-y-10">
      <section>
        <h1 className="font-display text-4xl leading-tight text-forest sm:text-6xl">
          Trouvez l'offre
          <br />
          qui vous correspond
        </h1>
        <p className="mt-4 max-w-xl text-lg text-muted">
          {meta
            ? `${meta.visible_offers.toLocaleString('fr-FR')} offres de Keejob, Farojob et Tanitjobs, classées par domaine.`
            : error
              ? `API injoignable : ${error}`
              : 'Chargement…'}
        </p>
      </section>

      <section className="grid gap-5 sm:grid-cols-3" aria-label="Aperçu du thème">
        <div className="rounded-card border-2 border-ink bg-lavender p-5 shadow-brutal">
          <p className="font-display text-xl">Télétravail</p>
        </div>
        <div className="rounded-card border-2 border-ink bg-sun p-5 shadow-brutal">
          <p className="font-display text-xl">Stage & SIVP</p>
        </div>
        <div className="rounded-card border-2 border-ink bg-lavender p-5 shadow-brutal">
          <p className="font-display text-xl">Nouvelles offres</p>
        </div>
      </section>

      <section className="flex flex-wrap items-center gap-4">
        <button
          type="button"
          className="rounded-lg border-2 border-ink bg-sun px-5 py-2.5 font-semibold shadow-brutal-sm transition-all hover:-translate-y-0.5 hover:shadow-brutal active:translate-x-[3px] active:translate-y-[3px] active:shadow-none"
        >
          Voir l'offre
        </button>
        <span className="rounded-full border-2 border-ink bg-forest-light px-3 py-1 text-sm font-semibold text-forest">
          Informatique & Télécom
        </span>
        {meta && (
          <span className="text-sm text-muted">
            Mise à jour : {new Date(meta.last_update ?? '').toLocaleString('fr-FR')} · modèle {meta.model_version}
          </span>
        )}
      </section>
    </div>
  )
}
