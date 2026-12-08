import { TriangleAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Stats } from '../api/types'
import PerDayChart from '../components/PerDayChart'
import RankedBars, { type BarItem } from '../components/RankedBars'
import { domainColor } from '../domains'
import { numberFormat } from '../format'

const TOP_GOVERNORATES = 10

/** "il y a 3 h" / "il y a 2 j" from a contract DATETIME (Tunis time, as shown by the server). */
function ago(iso: string | null): string {
  if (!iso) return '—'
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60_000)
  if (minutes < 60) return `il y a ${Math.max(1, minutes)} min`
  if (minutes < 48 * 60) return `il y a ${Math.round(minutes / 60)} h`
  return `il y a ${Math.round(minutes / 1440)} j`
}

/** Statistics of the visible offers: key numbers, offers per day, and ranked bars that open the offers. */
export default function StatsPage() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api
      .stats(30, controller.signal)
      .then(setStats)
      .catch((e: Error) => e.name !== 'AbortError' && setError(e.message))
    return () => controller.abort()
  }, [])

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-medium tracking-tight">Statistiques</h1>
      <p className="mt-2 max-w-2xl text-muted">
        Les offres actuellement visibles sur le portail, réunies depuis trois sites et classées par domaine par notre
        modèle de machine learning. Cliquez sur une barre pour voir les offres correspondantes.
      </p>

      {error ? (
        <div className="mt-8 flex items-center gap-3 rounded-card bg-surface p-6">
          <TriangleAlert className="text-muted" aria-hidden /> Le serveur ne répond pas : {error}
        </div>
      ) : !stats ? (
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-busy>
          {Array.from({ length: 4 }, (_, i) => (
            <div key={i} className="h-32 animate-pulse rounded-card bg-surface" />
          ))}
        </div>
      ) : (
        <Content stats={stats} />
      )}
    </div>
  )
}

function Content({ stats }: { stats: Stats }) {
  const total = stats.visible_offers
  const domains: BarItem[] = [...stats.by_domain]
    .sort((a, b) => b.count - a.count)
    .map((d) => ({ key: d.value, label: d.label ?? d.value, count: d.count, swatch: domainColor(d.value), to: `/?domain=${d.value}` }))
  const sources: BarItem[] = stats.by_source.map((s) => ({
    key: s.value, label: s.label ?? s.value, count: s.count, to: `/?source=${s.value}`,
  }))
  const govs = stats.by_governorate
  const others = govs.slice(TOP_GOVERNORATES).reduce((sum, g) => sum + g.count, 0)
  const governorates: BarItem[] = [
    ...govs.slice(0, TOP_GOVERNORATES).map((g) => ({
      key: g.value, label: g.value, count: g.count, to: `/?governorate=${encodeURIComponent(g.value)}`,
    })),
    ...(others ? [{ key: 'others', label: `${govs.length - TOP_GOVERNORATES} autres`, count: others }] : []),
  ]
  const contracts: BarItem[] = stats.by_contract.map((c) => ({
    key: c.value, label: c.value, count: c.count, to: `/?contract=${encodeURIComponent(c.value)}`,
  }))

  return (
    <div className="mt-8 space-y-6">
      {/* key numbers: a number reads better as a number than as a one-bar chart */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative overflow-hidden rounded-card bg-ink p-5 text-white">
          <div className="pointer-events-none absolute -top-14 -right-16 size-44 rounded-full bg-[#6b5cff] opacity-50 blur-3xl" aria-hidden />
          <p className="relative text-sm text-white/70">Offres visibles</p>
          <p className="relative mt-2 text-5xl font-semibold tracking-tight">{numberFormat.format(total)}</p>
          <p className="relative mt-2 text-xs text-white/60">originaux, non expirés, vus il y a moins de 7 jours</p>
        </div>
        <Tile label="Dernière mise à jour" value={ago(stats.last_update)} detail={stats.last_update ? new Date(stats.last_update).toLocaleString('fr-FR') : undefined} />
        <Tile
          label="Confiance moyenne du modèle"
          value={stats.average_confidence === null ? '—' : `${Math.round(stats.average_confidence * 100)} %`}
          detail={stats.model_version ?? undefined}
        />
        <Tile
          label="Offres à deux domaines"
          value={numberFormat.format(stats.with_secondary_domain)}
          detail="le modèle hésite entre deux domaines proches"
        />
      </div>

      <SinceLaunch stats={stats} />

      <PerDayChart days={stats.per_day} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <RankedBars title="Par domaine" note="Domaine principal prédit par le modèle." items={domains} total={total} wideLabels />
        <div className="space-y-6">
          <RankedBars title="Par site d'origine" items={sources} total={total} />
          <RankedBars
            title="Par type de contrat"
            note="Une offre peut proposer plusieurs contrats : les pourcentages dépassent 100 % au total."
            items={contracts}
            total={total}
          />
        </div>
      </div>

      <RankedBars title="Par gouvernorat" items={governorates} total={total} />
    </div>
  )
}

const longDay = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })

/** Everything collected since the first run, expired offers included (the tiles above count visible offers only). */
function SinceLaunch({ stats }: { stats: Stats }) {
  if (!stats.collected_since) return null
  const since = longDay.format(new Date(`${stats.collected_since}T00:00:00`))
  const items = [
    { value: stats.collected_total, label: 'offres collectées au total' },
    { value: stats.collected_new, label: 'nouvelles offres trouvées depuis la première collecte' },
    { value: stats.duplicates_found, label: 'doublons repérés et masqués' },
  ]
  return (
    <section className="rounded-card bg-surface p-5 sm:p-6" aria-labelledby="since-launch">
      <h2 id="since-launch" className="text-lg font-semibold">
        Depuis le lancement <span className="font-normal text-muted">· {since}</span>
      </h2>
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {items.map((it, i) => (
          <div key={it.label}>
            <p className="text-3xl font-semibold tracking-tight">
              {i === 1 ? '+' : ''}
              {numberFormat.format(it.value)}
            </p>
            <p className="mt-1 text-sm text-muted">{it.label}</p>
          </div>
        ))}
      </div>
    </section>
  )
}

function Tile({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <div className="rounded-card border border-line p-5">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight">{value}</p>
      {detail && <p className="mt-2 truncate text-xs text-muted" title={detail}>{detail}</p>}
    </div>
  )
}
