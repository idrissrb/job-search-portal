import { X } from 'lucide-react'
import type { FilterOptions } from '../api/types'
import { countFilters, LIST_KEYS, type ListKey, useOfferQuery } from '../hooks/useOfferQuery'
import { DATE_CHOICES } from '../filters'

/** Display label of a filter value (domain and site codes have a readable name). */
function labelOf(options: FilterOptions | null, key: ListKey, value: string): string {
  const list = key === 'domain' ? options?.domains : key === 'source' ? options?.sources : undefined
  return list?.find((o) => o.value === value)?.label ?? value
}

/** One pill per active filter, removed with one click, above the results. */
export default function ActiveFilters({ options }: { options: FilterOptions | null }) {
  const { query, update, toggle, clear } = useOfferQuery()
  if (countFilters(query) === 0 && !query.q) return null

  const pills: { key: string; label: string; remove: () => void }[] = []
  if (query.q) pills.push({ key: 'q', label: `« ${query.q} »`, remove: () => update({ q: undefined }) })
  for (const key of LIST_KEYS) {
    for (const value of query[key] ?? []) {
      pills.push({ key: `${key}=${value}`, label: labelOf(options, key, value), remove: () => toggle(key, value) })
    }
  }
  if (query.posted_within_days) {
    const choice = DATE_CHOICES.find((c) => c.days === query.posted_within_days)
    pills.push({
      key: 'days',
      label: choice?.label ?? `${query.posted_within_days} derniers jours`,
      remove: () => update({ posted_within_days: undefined }),
    })
  }
  if (query.salary_shown) pills.push({ key: 'salary', label: 'Salaire indiqué', remove: () => update({ salary_shown: false }) })

  return (
    <div className="mb-6 flex flex-wrap items-center gap-2" aria-label="Filtres actifs">
      {pills.map((pill) => (
        <button
          key={pill.key}
          type="button"
          onClick={pill.remove}
          className="flex items-center gap-1.5 rounded-full border border-ink/15 bg-surface py-1.5 pr-2.5 pl-3.5 text-sm font-medium hover:border-ink/40"
          aria-label={`Retirer le filtre ${pill.label}`}
        >
          {pill.label}
          <X size={14} aria-hidden />
        </button>
      ))}
      {pills.length > 1 && (
        <button type="button" onClick={clear} className="px-2 text-sm font-semibold text-muted hover:text-ink">
          Tout effacer
        </button>
      )}
    </div>
  )
}
