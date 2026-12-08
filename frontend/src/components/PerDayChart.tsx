import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { DayCount } from '../api/types'
import { numberFormat } from '../format'

const dayShort = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' })
const dayLong = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })
const asDate = (iso: string) => new Date(`${iso}T00:00:00`)

const INK = '#111111'
const GRID = '#e6e6e3'
const AXIS_TEXT = '#6b6b68'

/**
 * Offers published per day: one series -> one colour, no legend (the title names it), thin columns (<= 24 px)
 * with a 4 px rounded top, solid hairline grid, only the peak is labelled, tooltip on hover, table view below.
 */
export default function PerDayChart({ days }: { days: DayCount[] }) {
  const peak = days.reduce((best, d) => (d.count > best.count ? d : best), days[0] ?? { date: '', count: 0 })
  const total = days.reduce((sum, d) => sum + d.count, 0)

  return (
    <section className="rounded-card border border-line p-5 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-semibold">Offres publiées par jour</h2>
        <p className="text-sm text-muted">
          {days.length} derniers jours · {numberFormat.format(total)} offres visibles publiées sur cette période
        </p>
      </div>

      {/* height includes the x-axis band: no nested scroll */}
      <div className="mt-5 h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={days} margin={{ top: 22, right: 4, bottom: 0, left: -12 }} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke={GRID} strokeWidth={1} />
            <XAxis
              dataKey="date"
              tickFormatter={(iso: string) => dayShort.format(asDate(iso))}
              interval={Math.max(0, Math.ceil(days.length / 6) - 1)}
              tick={{ fill: AXIS_TEXT, fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: GRID }}
            />
            <YAxis allowDecimals={false} tick={{ fill: AXIS_TEXT, fontSize: 12 }} tickLine={false} axisLine={false} width={44} />
            <Tooltip
              cursor={{ fill: 'rgba(17, 17, 17, 0.05)' }}
              content={({ active, payload }) => {
                const day = active && payload?.length ? (payload[0].payload as DayCount) : null
                if (!day) return null
                return (
                  <div className="rounded-xl border border-line bg-white px-3 py-2 text-sm shadow-lg">
                    <p className="text-muted first-letter:uppercase">{dayLong.format(asDate(day.date))}</p>
                    <p className="font-semibold">{numberFormat.format(day.count)} offres</p>
                  </div>
                )
              }}
            />
            <Bar dataKey="count" fill={INK} maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false}>
              {/* selective label: the busiest day only */}
              <LabelList
                dataKey="count"
                position="top"
                content={({ x, y, width, value, index }) =>
                  days[index as number]?.date === peak.date ? (
                    <text
                      x={Number(x) + Number(width) / 2}
                      y={Number(y) - 6}
                      textAnchor="middle"
                      fontSize={12}
                      fontWeight={600}
                      fill={INK}
                    >
                      {numberFormat.format(Number(value))}
                    </text>
                  ) : null
                }
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <details className="mt-4 text-sm">
        <summary className="cursor-pointer font-semibold text-muted hover:text-ink">Voir les données</summary>
        <table className="mt-3 w-full text-left">
          <thead>
            <tr className="border-b border-line text-muted">
              <th className="py-1.5 font-medium">Jour</th>
              <th className="py-1.5 text-right font-medium">Offres publiées</th>
            </tr>
          </thead>
          <tbody>
            {[...days].reverse().map((d) => (
              <tr key={d.date} className="border-b border-line/60">
                <td className="py-1.5">{dayShort.format(asDate(d.date))}</td>
                <td className="py-1.5 text-right tabular-nums">{numberFormat.format(d.count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  )
}
