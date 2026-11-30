import { Briefcase, ChevronDown, Layers, MapPin, Search, SlidersHorizontal } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import type { FilterOptions, Meta, OfferCard as Offer, Option } from '../api/types'
import OfferCard from '../components/OfferCard'
import { numberFormat } from '../format'

/**
 * Step 3 (new style): layout preview with REAL offers and filter values from the API.
 * The search band and the filters are not wired yet (step 5).
 */
export default function OffersPage() {
  const [meta, setMeta] = useState<Meta | null>(null)
  const [options, setOptions] = useState<FilterOptions | null>(null)
  const [offers, setOffers] = useState<Offer[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const onError = (e: Error) => e.name !== 'AbortError' && setError(e.message)
    api.meta(controller.signal).then(setMeta).catch(onError)
    api.filters(controller.signal).then(setOptions).catch(onError)
    api.offers({ page_size: 9 }, controller.signal).then((p) => setOffers(p.items)).catch(onError)
    return () => controller.abort()
  }, [])

  return (
    <>
      <SearchBand />

      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-8 sm:px-6 lg:grid-cols-[250px_1fr]">
        <aside className="space-y-8">
          <PromoCard total={meta?.visible_offers} />
          <div>
            <h2 className="flex items-center justify-between text-lg font-semibold">
              Filtres <SlidersHorizontal size={18} aria-hidden />
            </h2>
            <FilterGroup title="Type de contrat" options={options?.contracts} />
            <FilterGroup title="Mode de travail" options={options?.work_modes} />
            <FilterGroup title="Niveau d'études" options={options?.education_levels} />
            <FilterGroup
              title="Site"
              options={options?.sources.map((s) => ({ ...s, value: s.label ?? s.value }))}
            />
          </div>
        </aside>

        <section aria-labelledby="offers-title">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <h1 id="offers-title" className="flex items-center gap-3 text-3xl font-medium tracking-tight">
              Offres d'emploi
              <span className="rounded-full border border-line px-3 py-0.5 text-base font-semibold">
                {meta ? numberFormat.format(meta.visible_offers) : '…'}
              </span>
            </h1>
            <p className="text-sm text-muted">
              Trier par : <span className="font-semibold text-ink">Plus récentes</span>
            </p>
          </div>

          {error && <p className="rounded-block bg-surface p-4 text-sm">API injoignable : {error}</p>}
          <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {offers.map((offer) => (
              <OfferCard key={offer.id} offer={offer} onDetails={(o) => window.open(o.url, '_blank', 'noopener')} />
            ))}
          </div>
        </section>
      </div>
    </>
  )
}

function SearchBand() {
  const fields = [
    { icon: Search, label: 'Métier, mot-clé…', bold: true },
    { icon: MapPin, label: 'Gouvernorat' },
    { icon: Briefcase, label: 'Expérience' },
    { icon: Layers, label: 'Domaine' },
  ]
  return (
    <div className="bg-ink pb-8 text-white">
      <div className="mx-auto grid max-w-7xl gap-3 px-4 sm:grid-cols-2 sm:px-6 lg:grid-cols-4 lg:gap-0">
        {fields.map(({ icon: Icon, label, bold }, i) => (
          <div
            key={label}
            className={`flex items-center gap-3 py-2 lg:px-5 ${i > 0 ? 'lg:border-l lg:border-white/15' : 'lg:pl-0'}`}
          >
            <span className="grid size-10 shrink-0 place-items-center rounded-full border border-white/25">
              <Icon size={18} aria-hidden />
            </span>
            <span className={`flex-1 text-sm ${bold ? 'font-semibold' : 'text-white/60'}`}>{label}</span>
            <ChevronDown size={16} className="text-white/60" aria-hidden />
          </div>
        ))}
      </div>
    </div>
  )
}

function PromoCard({ total }: { total?: number }) {
  return (
    <div className="relative overflow-hidden rounded-card bg-ink p-6 text-white">
      <div
        className="pointer-events-none absolute -top-16 -right-20 size-56 rounded-full bg-[#6b5cff] opacity-60 blur-3xl"
        aria-hidden
      />
      <div
        className="pointer-events-none absolute -bottom-20 -left-10 size-44 rounded-full bg-[#2ec4b6] opacity-40 blur-3xl"
        aria-hidden
      />
      <p className="relative text-2xl leading-tight font-semibold">
        {total ? numberFormat.format(total) : '…'} offres,
        <br />
        un seul endroit
      </p>
      <p className="relative mt-2 text-sm text-white/70">Keejob, Farojob et Tanitjobs, classées par domaine par IA.</p>
      <Link
        to="/stats"
        className="relative mt-5 block rounded-full bg-accent py-2.5 text-center text-sm font-semibold text-ink"
      >
        Voir les statistiques
      </Link>
    </div>
  )
}

function FilterGroup({ title, options }: { title: string; options?: Option[] }) {
  return (
    <fieldset className="mt-5">
      <legend className="mb-2 text-sm text-muted">{title}</legend>
      <ul className="space-y-2">
        {(options ?? []).slice(0, 6).map((o) => (
          <li key={o.value}>
            <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium">
              <input type="checkbox" className="size-4 rounded accent-ink" />
              <span className="flex-1">{o.value}</span>
              <span className="text-xs text-muted">{numberFormat.format(o.count)}</span>
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  )
}
