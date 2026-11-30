import { useState } from 'react'
import type { FilterOptions, Option } from '../api/types'
import { countFilters, type ListKey, useOfferQuery } from '../hooks/useOfferQuery'
import { DATE_CHOICES } from '../filters'
import CheckRow from './CheckRow'

const SHOWN = 5 // values shown before "Voir plus"

/** Left filters: contract, work mode, education, site (checkboxes), publication date (radio), salary shown. */
export default function FiltersPanel({ options }: { options: FilterOptions | null }) {
  const { query, update, clear } = useOfferQuery()

  return (
    <div>
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Filtres</h2>
        {countFilters(query) > 0 && (
          <button type="button" onClick={clear} className="text-sm font-semibold text-muted underline-offset-2 hover:underline">
            Tout effacer
          </button>
        )}
      </div>

      <Group title="Type de contrat" listKey="contract" options={options?.contracts} />
      <Group title="Mode de travail" listKey="work_mode" options={options?.work_modes} />
      <Group title="Niveau d'études" listKey="education" options={options?.education_levels} />
      <Group title="Site d'origine" listKey="source" options={options?.sources} />

      <fieldset className="mt-6">
        <legend className="mb-2 text-sm text-muted">Date de publication</legend>
        {DATE_CHOICES.map((choice) => (
          <CheckRow
            key={choice.label}
            type="radio"
            name="posted_within_days"
            label={choice.label}
            checked={query.posted_within_days === choice.days}
            onChange={() => update({ posted_within_days: choice.days })}
          />
        ))}
      </fieldset>

      <div className="mt-6 flex items-center justify-between gap-3 rounded-2xl bg-surface p-3">
        <span className="text-sm font-medium">
          Salaire indiqué
          {options && <span className="block text-xs font-normal text-muted">{options.salary_shown} offres</span>}
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={Boolean(query.salary_shown)}
          aria-label="Seulement les offres avec un salaire"
          onClick={() => update({ salary_shown: !query.salary_shown })}
          className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${query.salary_shown ? 'bg-ink' : 'bg-ink/20'}`}
        >
          <span
            className={`absolute top-0.5 left-0.5 size-5 rounded-full bg-white shadow transition-transform ${
              query.salary_shown ? 'translate-x-5' : ''
            }`}
          />
        </button>
      </div>
    </div>
  )
}

function Group({ title, listKey, options }: { title: string; listKey: ListKey; options?: Option[] }) {
  const { query, toggle } = useOfferQuery()
  const [expanded, setExpanded] = useState(false)
  const selected = query[listKey] ?? []
  const all = options ?? []
  // selected values always stay visible, even when the list is folded
  const shown = expanded ? all : all.filter((o, i) => i < SHOWN || selected.includes(o.value))

  return (
    <fieldset className="mt-6">
      <legend className="mb-2 text-sm text-muted">{title}</legend>
      {shown.map((o) => (
        <CheckRow
          key={o.value}
          label={o.label ?? o.value}
          count={o.count}
          checked={selected.includes(o.value)}
          onChange={() => toggle(listKey, o.value)}
        />
      ))}
      {all.length > SHOWN && (
        <button
          type="button"
          onClick={() => setExpanded((e) => !e)}
          className="mt-1 text-sm font-semibold underline-offset-2 hover:underline"
        >
          {expanded ? 'Voir moins' : `Voir plus (${all.length - SHOWN})`}
        </button>
      )}
    </fieldset>
  )
}
