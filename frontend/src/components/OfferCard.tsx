import type { OfferCard as Offer } from '../api/types'
import { domainColor } from '../domains'
import { formatDate, formatSalary, initial, splitValues } from '../format'

const MAX_TAGS = 4

/** Tags shown on the card: contract types, experience, work mode, education level (in that order). */
function tags(offer: Offer): string[] {
  const contracts = splitValues(offer.contract_type).filter((c) => c !== 'Autre')
  const experience = offer.experience ? [offer.experience === 'Aucune' ? 'Débutant' : offer.experience] : []
  return [...contracts, ...experience, ...splitValues(offer.work_mode), ...splitValues(offer.education_level)]
}

interface Props {
  offer: Offer
  onDetails?: (offer: Offer) => void
}

/**
 * One offer: a white rounded card holding a pastel block (colour = predicted domain),
 * then the salary (or governorate), the place and a black "Détails" button.
 */
export default function OfferCard({ offer, onDetails }: Props) {
  const all = tags(offer)
  const shown = all.slice(0, MAX_TAGS)
  const salary = formatSalary(offer.salary)
  const place = [offer.governorate ?? offer.location, offer.source_name].filter(Boolean).join(' · ')

  return (
    <article className="flex flex-col rounded-card border border-line bg-white p-2 transition-shadow hover:shadow-lg">
      <div className="flex flex-1 flex-col rounded-block p-4" style={{ backgroundColor: domainColor(offer.predicted_domain) }}>
        <div className="flex items-start justify-between gap-2">
          <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-3 py-1 text-xs font-semibold">{formatDate(offer.date_posted)}</span>
          <span className="min-w-0 text-right text-[11px] font-semibold leading-tight text-ink/70">
            {offer.domain_name}
            {offer.secondary_domain_name && <span className="block font-medium text-ink/50">+ {offer.secondary_domain_name}</span>}
          </span>
        </div>

        <div className="mt-4 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">{offer.company ?? 'Entreprise non précisée'}</p>
            <h3 className="mt-1 line-clamp-3 text-xl font-semibold leading-snug">{offer.title}</h3>
          </div>
          <span
            className="grid size-10 shrink-0 place-items-center rounded-full bg-ink text-base font-bold text-white"
            aria-hidden
          >
            {initial(offer.company)}
          </span>
        </div>

        {shown.length > 0 && (
          <ul className="mt-4 flex flex-wrap gap-1.5" aria-label="Caractéristiques">
            {shown.map((tag) => (
              <li key={tag} className="rounded-full border border-ink/40 px-2.5 py-0.5 text-xs font-medium">
                {tag}
              </li>
            ))}
            {all.length > MAX_TAGS && (
              <li className="rounded-full px-1.5 py-0.5 text-xs font-medium text-ink/60">+{all.length - MAX_TAGS}</li>
            )}
          </ul>
        )}
      </div>

      <div className="flex items-center justify-between gap-3 px-3 pt-3 pb-2">
        <div className="min-w-0">
          <p className="truncate font-bold">{salary ?? offer.governorate ?? 'Tunisie'}</p>
          <p className="truncate text-sm text-muted">{salary ? place : offer.source_name}</p>
        </div>
        <button
          type="button"
          onClick={() => onDetails?.(offer)}
          className="shrink-0 rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white transition-transform hover:scale-[1.03] active:scale-95"
        >
          Détails
        </button>
      </div>
    </article>
  )
}
