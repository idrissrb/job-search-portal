import { Check, ChevronDown, type LucideIcon } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import type { Option } from '../api/types'
import { numberFormat } from '../format'

interface Props {
  icon: LucideIcon
  label: string                 // shown when nothing is selected, e.g. "Gouvernorat"
  options: Option[]
  selected: string[]
  onToggle: (value: string) => void
  onClear: () => void
  /** Small screens: where the open list is anchored, so it never goes off screen (3 menus side by side). */
  align?: 'left' | 'center' | 'right'
}

const ALIGN = {
  left: 'left-0',
  center: 'left-1/2 -translate-x-1/2 sm:left-0 sm:translate-x-0',
  right: 'right-0 sm:right-auto sm:left-0',
}

/**
 * A field of the black search band: opens a list of checkboxes with the number of offers of each value
 * (for the current search; values giving no offer are greyed out).
 * Small screens: a compact pill; from `sm`: the icon circle + label of the large layout.
 */
export default function Dropdown({ icon: Icon, label, options, selected, onToggle, onClear, align = 'left' }: Props) {
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const listId = useId()

  useEffect(() => {
    if (!open) return
    const onClick = (e: MouseEvent) => root.current && !root.current.contains(e.target as Node) && setOpen(false)
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const labelOf = (value: string) => options.find((o) => o.value === value)?.label ?? value
  const summary =
    selected.length === 0 ? label : selected.length === 1 ? labelOf(selected[0]) : `${label} · ${selected.length}`
  const active = selected.length > 0

  return (
    <div ref={root} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`${label} : ${active ? summary : 'tous'}`}
        className={`flex w-full items-center gap-2 rounded-full border px-3 py-2 text-left sm:gap-3 sm:rounded-none sm:border-0 sm:px-0 ${
          active ? 'border-accent bg-accent/15' : 'border-white/20'
        }`}
      >
        <span
          className={`grid shrink-0 place-items-center rounded-full sm:size-10 sm:border ${
            active ? 'text-accent sm:border-accent sm:bg-accent sm:text-ink' : 'sm:border-white/25'
          }`}
        >
          <Icon className="size-4 sm:size-[18px]" aria-hidden />
        </span>
        <span className={`flex-1 truncate text-xs sm:text-sm ${active ? 'font-semibold' : 'text-white/60'}`}>
          {summary}
        </span>
        <ChevronDown
          size={16}
          className={`hidden text-white/60 transition-transform sm:block ${open ? 'rotate-180' : ''}`}
          aria-hidden
        />
      </button>

      {open && (
        <div
          id={listId}
          role="group"
          aria-label={label}
          className={`absolute top-full z-30 mt-2 max-h-80 w-[min(18rem,calc(100vw-2rem))] overflow-y-auto rounded-2xl border border-line bg-white p-2 text-ink shadow-xl sm:w-full sm:min-w-64 ${ALIGN[align]}`}
        >
          {options.length === 0 && <p className="p-3 text-sm text-muted">Aucune valeur</p>}
          {options.map((o) => {
            const checked = selected.includes(o.value)
            const empty = o.count === 0 && !checked
            return (
              <label
                key={o.value}
                className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm ${
                  empty ? 'cursor-default text-ink/35' : 'cursor-pointer hover:bg-surface'
                }`}
              >
                <input
                  type="checkbox"
                  className="peer sr-only"
                  checked={checked}
                  disabled={empty}
                  onChange={() => onToggle(o.value)}
                />
                <span
                  className={`grid size-4.5 shrink-0 place-items-center rounded-md border peer-focus-visible:ring-2 peer-focus-visible:ring-accent ${
                    checked ? 'border-ink bg-ink text-white' : 'border-ink/30'
                  }`}
                  aria-hidden
                >
                  {checked && <Check size={12} strokeWidth={3} />}
                </span>
                <span className="flex-1 font-medium">{o.label ?? o.value}</span>
                <span className={`text-xs ${empty ? 'text-ink/30' : 'text-muted'}`}>{numberFormat.format(o.count)}</span>
              </label>
            )
          })}
          {selected.length > 0 && (
            <button
              type="button"
              onClick={onClear}
              className="mt-1 w-full rounded-xl px-3 py-2 text-left text-sm font-semibold text-muted hover:bg-surface"
            >
              Effacer
            </button>
          )}
        </div>
      )}
    </div>
  )
}
