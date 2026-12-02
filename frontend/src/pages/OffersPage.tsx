import { SearchX, TriangleAlert } from 'lucide-react'
import { type ReactNode, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { api, type SortOrder } from '../api/client'
import type { FilterOptions, Meta, OfferPage } from '../api/types'
import ActiveFilters from '../components/ActiveFilters'
import FiltersPanel from '../components/FiltersPanel'
import MobileFilters from '../components/MobileFilters'
import OfferCard from '../components/OfferCard'
import OfferDrawer from '../components/OfferDrawer'
import OfferCardSkeleton from '../components/OfferCardSkeleton'
import Pagination from '../components/Pagination'
import SearchBand from '../components/SearchBand'
import { numberFormat } from '../format'
import { countFilters, effectiveSort, useOfferQuery } from '../hooks/useOfferQuery'
import { useOpenOffer } from '../hooks/useOpenOffer'

const SORT_LABELS: Record<SortOrder, string> = {
  relevance: 'Pertinence',
  recent: 'Plus récentes',
  deadline: 'Date limite proche',
}

/** The Offers page: search band, filters (left), results grid with sort and pages. */
export default function OffersPage() {
  const { query, update, clear } = useOfferQuery()
  const { openId, open, close } = useOpenOffer()
  const [meta, setMeta] = useState<Meta | null>(null)
  const [options, setOptions] = useState<FilterOptions | null>(null)
  const [result, setResult] = useState<OfferPage | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const resultsTop = useRef<HTMLElement>(null)

  // once: the numbers of the promo card
  useEffect(() => {
    const controller = new AbortController()
    api.meta(controller.signal).then(setMeta).catch(() => {})
    return () => controller.abort()
  }, [])

  // the filter values and their numbers follow the search (facets); sort and page do not change them
  const filterKey = JSON.stringify({ ...query, sort: undefined, page: undefined })
  useEffect(() => {
    const controller = new AbortController()
    api.filters(query, controller.signal).then(setOptions).catch(() => {})
    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `filterKey` is the query without sort/page
  }, [filterKey])

  // every time the URL (= the query) changes: load the matching offers; a newer query cancels the older one
  const key = JSON.stringify(query)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    api
      .offers({ ...query, sort: effectiveSort(query) }, controller.signal)
      .then((page) => {
        setResult(page)
        setLoading(false)
      })
      .catch((e: Error) => {
        if (e.name === 'AbortError') return
        setError(e.message)
        setLoading(false)
      })
    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `key` is the query
  }, [key])

  const goToPage = (page: number) => {
    update({ page })
    resultsTop.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const sort = effectiveSort(query)
  const sorts: SortOrder[] = query.q ? ['relevance', 'recent', 'deadline'] : ['recent', 'deadline']
  const filtered = countFilters(query) > 0 || Boolean(query.q)

  return (
    <>
      <SearchBand options={options} />

      {/* grid-cols-1 / minmax(0,1fr): a column never grows to fit a long unbroken text (otherwise the page
          gets wider than the phone screen and the black band stops short when zooming out) */}
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-4 py-8 sm:px-6 lg:grid-cols-[250px_minmax(0,1fr)]">
        <aside className="hidden space-y-8 lg:block">
          <PromoCard total={meta?.visible_offers} />
          <FiltersPanel options={options} />
        </aside>

        <section ref={resultsTop} aria-labelledby="offers-title" className="scroll-mt-4">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <h1 id="offers-title" className="flex items-center gap-3 text-3xl font-medium tracking-tight">
              {query.q ? 'Résultats' : "Offres d'emploi"}
              <span className="rounded-full border border-line px-3 py-0.5 text-base font-semibold" aria-live="polite">
                {result ? numberFormat.format(result.total) : '…'}
              </span>
            </h1>
            <div className="flex items-center gap-2">
            <MobileFilters options={options} total={result?.total} />
            <label className="flex items-center gap-2 text-sm text-muted">
              <span className="hidden sm:inline">Trier par :</span>
              <select
                value={sort}
                onChange={(e) => update({ sort: e.target.value as SortOrder })}
                className="cursor-pointer rounded-full border border-line bg-white px-3 py-1.5 font-semibold text-ink"
              >
                {sorts.map((s) => (
                  <option key={s} value={s}>
                    {SORT_LABELS[s]}
                  </option>
                ))}
              </select>
            </label>
            </div>
          </div>

          <ActiveFilters options={options} />

          {error ? (
            <Message icon={TriangleAlert} title="Le serveur ne répond pas" text={error}>
              <button type="button" onClick={() => update({})} className="rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white">
                Réessayer
              </button>
            </Message>
          ) : !loading && result?.total === 0 ? (
            <Message
              icon={SearchX}
              title="Aucune offre ne correspond"
              text="Essayez un autre mot-clé ou retirez quelques filtres."
            >
              {filtered && (
                <button type="button" onClick={clear} className="rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white">
                  Effacer la recherche et les filtres
                </button>
              )}
            </Message>
          ) : (
            <div
              className={`grid grid-cols-1 gap-5 transition-opacity sm:grid-cols-2 xl:grid-cols-3 ${loading && result ? 'opacity-50' : ''}`}
              aria-busy={loading}
            >
              {!result
                ? Array.from({ length: 9 }, (_, i) => <OfferCardSkeleton key={i} />)
                : result.items.map((offer) => (
                    <OfferCard key={offer.id} offer={offer} onDetails={(o) => open(o.id)} />
                  ))}
            </div>
          )}

          {result && !error && <Pagination page={result.page} pages={result.pages} onPage={goToPage} />}
        </section>
      </div>

      {openId && (
        <OfferDrawer key={openId} id={openId} initial={result?.items.find((o) => o.id === openId)} onClose={close} />
      )}
    </>
  )
}

function Message({
  icon: Icon,
  title,
  text,
  children,
}: {
  icon: typeof SearchX
  title: string
  text: string
  children?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center rounded-card bg-surface px-6 py-14 text-center">
      <Icon size={36} className="text-muted" aria-hidden />
      <p className="mt-4 text-lg font-semibold">{title}</p>
      <p className="mt-1 max-w-md text-sm text-muted">{text}</p>
      {children && <div className="mt-6">{children}</div>}
    </div>
  )
}

function PromoCard({ total }: { total?: number }) {
  return (
    <div className="relative overflow-hidden rounded-card bg-ink p-6 text-white">
      <div className="pointer-events-none absolute -top-16 -right-20 size-56 rounded-full bg-[#6b5cff] opacity-60 blur-3xl" aria-hidden />
      <div className="pointer-events-none absolute -bottom-20 -left-10 size-44 rounded-full bg-[#2ec4b6] opacity-40 blur-3xl" aria-hidden />
      <p className="relative text-2xl leading-tight font-semibold">
        {total ? numberFormat.format(total) : '…'} offres,
        <br />
        un seul endroit
      </p>
      <p className="relative mt-2 text-sm text-white/70">Keejob, Farojob et Tanitjobs, classées par domaine par IA.</p>
      <Link to="/stats" className="relative mt-5 block rounded-full bg-accent py-2.5 text-center text-sm font-semibold text-ink">
        Voir les statistiques
      </Link>
    </div>
  )
}
