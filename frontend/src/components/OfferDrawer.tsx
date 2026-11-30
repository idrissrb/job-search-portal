import {
  Briefcase,
  CalendarClock,
  CalendarDays,
  Check,
  Copy,
  ExternalLink,
  GraduationCap,
  Laptop,
  MapPin,
  Sparkles,
  Wallet,
  X,
  type LucideIcon,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { ApiError, api } from '../api/client'
import type { OfferCard, OfferDetail } from '../api/types'
import { domainColor } from '../domains'
import { formatDate, formatSalary, initial, splitValues } from '../format'

interface Props {
  id: string
  initial?: OfferCard // the card already on screen: shown at once, the description arrives just after
  onClose: () => void
}

/** Days from today to an ISO date (negative = past). */
function daysUntil(iso: string): number {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return Math.round((new Date(`${iso}T00:00:00`).getTime() - today.getTime()) / 86_400_000)
}

/** Side panel with everything about one offer, and the link to apply on the original site. */
export default function OfferDrawer({ id, initial: card, onClose }: Props) {
  const [detail, setDetail] = useState<OfferDetail | null>(null)
  const [missing, setMissing] = useState(false)
  const [copied, setCopied] = useState(false)
  const closeButton = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    // state starts empty for each offer: the parent gives the panel key={id}
    const controller = new AbortController()
    api
      .offer(id, controller.signal)
      .then(setDetail)
      .catch((e: Error) => {
        if (e instanceof ApiError && e.status === 404) setMissing(true)
      })
    return () => controller.abort()
  }, [id])

  useEffect(() => {
    closeButton.current?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [onClose])

  const offer: OfferCard | null = detail ?? (card?.id === id ? card : null)

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      /* clipboard refused (insecure context): nothing to do */
    }
  }

  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-labelledby="offer-title">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Fermer" onClick={onClose} />
      <div className="absolute inset-y-0 right-0 flex w-full flex-col bg-white shadow-2xl sm:w-[min(560px,92vw)] sm:rounded-l-card">
        {missing ? (
          <Gone onClose={onClose} />
        ) : !offer ? (
          <div className="flex-1 animate-pulse p-6">
            <div className="h-48 rounded-block bg-surface" />
            <div className="mt-6 h-4 w-2/3 rounded bg-surface" />
            <div className="mt-3 h-4 w-1/2 rounded bg-surface" />
          </div>
        ) : (
          <>
            <div className="flex-1 overflow-y-auto p-4 sm:p-6">
              {/* header in the colour of the domain, like the card */}
              <div className="rounded-block p-5" style={{ backgroundColor: domainColor(offer.predicted_domain) }}>
                <div className="flex items-start justify-between gap-3">
                  <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold">
                    {offer.source_name} · {formatDate(offer.date_posted)}
                  </span>
                  <button
                    ref={closeButton}
                    type="button"
                    onClick={onClose}
                    aria-label="Fermer les détails"
                    className="grid size-9 place-items-center rounded-full bg-white hover:bg-white/70"
                  >
                    <X size={18} />
                  </button>
                </div>
                <div className="mt-5 flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <p className="text-sm font-medium">{offer.company ?? 'Entreprise non précisée'}</p>
                    <h2 id="offer-title" className="mt-1 text-2xl leading-snug font-semibold">
                      {offer.title}
                    </h2>
                  </div>
                  <span className="grid size-12 shrink-0 place-items-center rounded-full bg-ink text-lg font-bold text-white" aria-hidden>
                    {initial(offer.company)}
                  </span>
                </div>
              </div>

              <Facts offer={offer} />
              <Domain offer={offer} />
              {offer.also_on.length > 0 && (
                <section className="mt-5">
                  <h3 className="text-sm font-semibold text-muted">Cette offre est aussi publiée</h3>
                  <ul className="mt-3 space-y-2">
                    {offer.also_on.map((copy) => (
                      <li key={copy.id}>
                        <a
                          href={copy.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center justify-between rounded-2xl border border-line px-4 py-3 text-sm font-medium hover:bg-surface"
                        >
                          {copy.source === offer.source ? `Republiée sur ${copy.source_name}` : `Voir sur ${copy.source_name}`}
                          <ExternalLink size={16} aria-hidden />
                        </a>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              <section className="mt-7">
                <h3 className="text-lg font-semibold">Description</h3>
                {detail ? (
                  detail.description ? (
                    <p className="mt-3 text-[15px] leading-relaxed whitespace-pre-line text-ink/85">{detail.description}</p>
                  ) : (
                    <p className="mt-3 text-sm text-muted">Pas de description : voir l'offre sur {offer.source_name}.</p>
                  )
                ) : (
                  <div className="mt-3 space-y-2" aria-label="Chargement de la description">
                    {[100, 95, 98, 70].map((w) => (
                      <div key={w} className="h-3.5 animate-pulse rounded bg-surface" style={{ width: `${w}%` }} />
                    ))}
                  </div>
                )}
              </section>

            </div>

            <div className="flex gap-2 border-t border-line p-4">
              <a
                href={offer.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex flex-1 items-center justify-center gap-2 rounded-full bg-ink py-3 text-sm font-semibold text-white"
              >
                Postuler sur {offer.source_name}
                <ExternalLink size={16} aria-hidden />
              </a>
              <button
                type="button"
                onClick={copyLink}
                className="flex items-center gap-2 rounded-full border border-line px-4 text-sm font-semibold hover:bg-surface"
              >
                {copied ? <Check size={16} /> : <Copy size={16} />}
                <span className="hidden sm:inline">{copied ? 'Copié' : 'Copier le lien'}</span>
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

/** "Kalâa Kebira, Sousse, Tunisie" already names the governorate: do not repeat it. */
function place(offer: OfferCard): string | null {
  const { location, governorate } = offer
  if (!location) return governorate
  if (!governorate || location.toLowerCase().includes(governorate.toLowerCase())) return location
  return `${location} · ${governorate}`
}

function Facts({ offer }: { offer: OfferCard }) {
  const deadline = offer.date_expires ? daysUntil(offer.date_expires) : null
  const facts: [LucideIcon, string, string | null][] = [
    [MapPin, 'Lieu', place(offer)],
    [Briefcase, 'Contrat', splitValues(offer.contract_type).join(', ') || null],
    [Sparkles, 'Expérience', offer.experience === 'Aucune' ? 'Débutant accepté' : offer.experience],
    [GraduationCap, "Niveau d'études", offer.education_level],
    [Laptop, 'Mode de travail', offer.work_mode],
    [Wallet, 'Salaire', formatSalary(offer.salary)],
    [CalendarDays, 'Publiée le', formatDate(offer.date_posted) || null],
    [
      CalendarClock,
      'Date limite',
      offer.date_expires
        ? `${formatDate(offer.date_expires)}${deadline !== null && deadline >= 0 ? (deadline === 0 ? " (aujourd'hui)" : ` (encore ${deadline} j)`) : ''}`
        : null,
    ],
  ]
  return (
    <dl className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
      {facts.map(([Icon, label, value]) => (
        <div key={label} className="flex items-start gap-3 rounded-2xl bg-surface p-3">
          <Icon size={18} className="mt-0.5 shrink-0 text-muted" aria-hidden />
          <div className="min-w-0">
            <dt className="text-xs text-muted">{label}</dt>
            <dd className={`text-sm font-semibold ${value ? '' : 'font-normal text-muted'}`}>{value ?? 'Non précisé'}</dd>
          </div>
        </div>
      ))}
    </dl>
  )
}

function Domain({ offer }: { offer: OfferCard }) {
  if (!offer.domain_name) return null
  const bar = (name: string, confidence: number | null, main: boolean) => (
    <div>
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span className={main ? 'font-semibold' : 'font-medium text-ink/70'}>{name}</span>
        {confidence !== null && <span className="text-muted">{Math.round(confidence * 100)} %</span>}
      </div>
      {confidence !== null && (
        <div className="mt-1.5 h-2 rounded-full bg-surface">
          <div
            className={`h-2 rounded-full ${main ? 'bg-ink' : 'bg-ink/40'}`}
            style={{ width: `${Math.max(4, Math.round(confidence * 100))}%` }}
          />
        </div>
      )}
    </div>
  )
  return (
    <section className="mt-7 rounded-2xl border border-line p-4">
      <h3 className="flex items-center gap-2 font-semibold">
        <Sparkles size={18} aria-hidden /> Domaine prédit par le modèle
      </h3>
      <p className="mt-1 text-xs text-muted">
        Classé automatiquement d'après le titre et la description (confiance = probabilité donnée par le modèle).
      </p>
      <div className="mt-4 space-y-3">
        {bar(offer.domain_name, offer.confidence, true)}
        {offer.secondary_domain_name && bar(offer.secondary_domain_name, offer.secondary_confidence, false)}
      </div>
    </section>
  )
}

function Gone({ onClose }: { onClose: () => void }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
      <p className="text-xl font-semibold">Cette offre n'est plus disponible</p>
      <p className="mt-2 max-w-sm text-sm text-muted">
        Elle a expiré ou n'est plus publiée sur son site d'origine.
      </p>
      <button type="button" onClick={onClose} className="mt-6 rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white">
        Retour aux offres
      </button>
    </div>
  )
}
