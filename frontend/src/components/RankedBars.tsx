import { useNavigate } from 'react-router'
import { numberFormat } from '../format'

export interface BarItem {
  key: string
  label: string
  count: number
  swatch?: string      // small colour chip beside the name (e.g. the domain colour of the cards)
  to?: string          // where a click goes (the Offers page filtered on this value); none = not clickable
}

interface Props {
  title: string
  note?: string
  items: BarItem[]
  total?: number       // to show a share (%) next to each value
  wideLabels?: boolean // long names (domains): a wider name column
}

/**
 * Ranked horizontal bars, largest first, one colour (dataviz rule: one series = one hue; identity, when it
 * matters, comes from the swatch beside the name). The value sits at the bar tip; every row is a link to the
 * matching offers. A table view of the same numbers is one click away.
 */
export default function RankedBars({ title, note, items, total, wideLabels }: Props) {
  const navigate = useNavigate()
  const max = Math.max(1, ...items.map((i) => i.count))

  return (
    <section className="rounded-card border border-line p-5 sm:p-6">
      <h2 className="text-lg font-semibold">{title}</h2>
      {note && <p className="mt-1 text-sm text-muted">{note}</p>}

      <ul className="mt-5 space-y-1">
        {items.map((item) => {
          const share = total ? Math.round((item.count / total) * 100) : null
          const row = (
            <>
              <span className="flex min-w-0 items-center gap-2 text-sm font-medium">
                {item.swatch && (
                  <span className="size-3 shrink-0 rounded-[4px] border border-ink/15" style={{ backgroundColor: item.swatch }} aria-hidden />
                )}
                <span className="truncate" title={item.label}>{item.label}</span>
              </span>
              <span className="flex items-center gap-2">
                <span className="h-3 flex-1 rounded-r-[4px] bg-transparent">
                  <span
                    className={`block h-3 rounded-r-[4px] transition-colors ${
                      item.to ? 'bg-ink group-hover:bg-ink/75' : 'bg-ink/25' /* a group (e.g. "14 autres"), not one value */
                    }`}
                    style={{ width: `${Math.max(1.5, (item.count / max) * 100)}%` }}
                  />
                </span>
                <span className="w-20 shrink-0 text-right text-sm font-semibold tabular-nums">
                  {numberFormat.format(item.count)}
                  {share !== null && <span className="ml-1 text-xs font-normal text-muted">{share} %</span>}
                </span>
              </span>
            </>
          )
          const layout = `grid w-full grid-cols-1 gap-1.5 rounded-xl px-2 py-2 text-left sm:items-center sm:gap-4 ${
            wideLabels ? 'sm:grid-cols-[minmax(0,15.5rem)_minmax(0,1fr)]' : 'sm:grid-cols-[minmax(0,11rem)_minmax(0,1fr)]'
          }`
          return (
            <li key={item.key}>
              {item.to ? (
                <button
                  type="button"
                  onClick={() => navigate(item.to!)}
                  className={`group ${layout} cursor-pointer hover:bg-surface`}
                  aria-label={`${item.label} : ${numberFormat.format(item.count)} offres — voir ces offres`}
                >
                  {row}
                </button>
              ) : (
                <div className={layout}>{row}</div>
              )}
            </li>
          )
        })}
      </ul>

      <details className="mt-4 text-sm">
        <summary className="cursor-pointer font-semibold text-muted hover:text-ink">Voir les données</summary>
        <table className="mt-3 w-full text-left">
          <thead>
            <tr className="border-b border-line text-muted">
              <th className="py-1.5 font-medium">{title}</th>
              <th className="py-1.5 text-right font-medium">Offres</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.key} className="border-b border-line/60">
                <td className="py-1.5">{item.label}</td>
                <td className="py-1.5 text-right tabular-nums">{numberFormat.format(item.count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  )
}
