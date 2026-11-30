import { SlidersHorizontal, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FilterOptions } from '../api/types'
import { numberFormat } from '../format'
import { countFilters, useOfferQuery } from '../hooks/useOfferQuery'
import FiltersPanel from './FiltersPanel'

/** Small screens: a "Filtres (n)" button opening the filters in a side panel. Hidden on large screens. */
export default function MobileFilters({ options, total }: { options: FilterOptions | null; total?: number }) {
  const { query } = useOfferQuery()
  const [open, setOpen] = useState(false)
  const active = countFilters(query)

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden' // the page behind does not scroll
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [open])

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 rounded-full border border-line px-4 py-2 text-sm font-semibold lg:hidden"
      >
        <SlidersHorizontal size={16} aria-hidden />
        Filtres{active > 0 && ` (${active})`}
      </button>

      {open && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Filtres">
          <button type="button" className="absolute inset-0 bg-black/40" aria-label="Fermer" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 flex w-[min(360px,90vw)] flex-col bg-white shadow-2xl">
            <div className="flex-1 overflow-y-auto p-5">
              <div className="mb-2 flex justify-end">
                <button type="button" onClick={() => setOpen(false)} aria-label="Fermer les filtres" className="rounded-full p-1.5 hover:bg-surface">
                  <X size={20} />
                </button>
              </div>
              <FiltersPanel options={options} />
            </div>
            <div className="border-t border-line p-4">
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="w-full rounded-full bg-ink py-3 text-sm font-semibold text-white"
              >
                {total === undefined ? 'Voir les offres' : `Voir les ${numberFormat.format(total)} offres`}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
