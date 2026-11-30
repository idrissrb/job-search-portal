import { Briefcase, Layers, MapPin, Search, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FilterOptions } from '../api/types'
import { useDebounced } from '../hooks/useDebounced'
import { useOfferQuery } from '../hooks/useOfferQuery'
import Dropdown from './Dropdown'

/** The black band under the top bar: free-text search + governorate, experience and domain menus. */
export default function SearchBand({ options }: { options: FilterOptions | null }) {
  const { query, update, toggle } = useOfferQuery()
  const [text, setText] = useState(query.q ?? '')
  const debounced = useDebounced(text.trim(), 300)

  // typing -> URL (0.3 s after the last key; replace: no history entry per letter)
  useEffect(() => {
    if (debounced !== (query.q ?? '')) update({ q: debounced || undefined }, { replace: true })
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only when the typed text settles
  }, [debounced])

  // URL -> field (filters cleared, Back button…)
  useEffect(() => {
    setText((current) => (current.trim() === (query.q ?? '') ? current : (query.q ?? '')))
  }, [query.q])

  const cell = 'py-1 lg:px-5'
  return (
    <div className="bg-ink pb-8 text-white">
      <div className="mx-auto grid max-w-7xl gap-2 px-4 sm:grid-cols-2 sm:px-6 lg:grid-cols-4 lg:gap-0">
        <div className={`${cell} lg:pl-0`}>
          <label className="flex items-center gap-3 py-2">
            <span className="grid size-10 shrink-0 place-items-center rounded-full border border-white/25">
              <Search size={18} aria-hidden />
            </span>
            <span className="sr-only">Rechercher un métier ou un mot-clé</span>
            <input
              type="search"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Métier, mot-clé…"
              className="min-w-0 flex-1 bg-transparent text-sm font-semibold text-white placeholder:font-normal placeholder:text-white/60 focus:outline-none [&::-webkit-search-cancel-button]:hidden"
            />
            {text && (
              <button type="button" onClick={() => setText('')} aria-label="Effacer la recherche">
                <X size={16} className="text-white/60 hover:text-white" />
              </button>
            )}
          </label>
        </div>
        <div className={`${cell} lg:border-l lg:border-white/15`}>
          <Dropdown
            icon={MapPin}
            label="Gouvernorat"
            options={options?.governorates ?? []}
            selected={query.governorate ?? []}
            onToggle={(v) => toggle('governorate', v)}
            onClear={() => update({ governorate: undefined })}
          />
        </div>
        <div className={`${cell} lg:border-l lg:border-white/15`}>
          <Dropdown
            icon={Briefcase}
            label="Expérience"
            options={options?.experiences ?? []}
            selected={query.experience ?? []}
            onToggle={(v) => toggle('experience', v)}
            onClear={() => update({ experience: undefined })}
          />
        </div>
        <div className={`${cell} lg:border-l lg:border-white/15`}>
          <Dropdown
            icon={Layers}
            label="Domaine"
            options={(options?.domains ?? []).filter((d) => d.count > 0)}
            selected={query.domain ?? []}
            onToggle={(v) => toggle('domain', v)}
            onClear={() => update({ domain: undefined })}
          />
        </div>
      </div>
    </div>
  )
}
