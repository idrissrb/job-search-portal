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
}

/** A field of the black search band: opens a list of checkboxes with the number of offers of each value. */
export default function Dropdown({ icon: Icon, label, options, selected, onToggle, onClear }: Props) {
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

  return (
    <div ref={root} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls={listId}
        className="flex w-full items-center gap-3 py-2 text-left"
      >
        <span
          className={`grid size-10 shrink-0 place-items-center rounded-full border ${
            selected.length ? 'border-accent bg-accent text-ink' : 'border-white/25'
          }`}
        >
          <Icon size={18} aria-hidden />
        </span>
        <span className={`flex-1 truncate text-sm ${selected.length ? 'font-semibold' : 'text-white/60'}`}>
          {summary}
        </span>
        <ChevronDown size={16} className={`text-white/60 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden />
      </button>

      {open && (
        <div
          id={listId}
          role="group"
          aria-label={label}
          className="absolute top-full left-0 z-30 mt-2 max-h-80 w-full min-w-64 overflow-y-auto rounded-2xl border border-line bg-white p-2 text-ink shadow-xl"
        >
          {options.length === 0 && <p className="p-3 text-sm text-muted">Aucune valeur</p>}
          {options.map((o) => {
            const checked = selected.includes(o.value)
            return (
              <label
                key={o.value}
                className="flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2 text-sm hover:bg-surface"
              >
                <input type="checkbox" className="peer sr-only" checked={checked} onChange={() => onToggle(o.value)} />
                <span
                  className={`grid size-4.5 shrink-0 place-items-center rounded-md border peer-focus-visible:ring-2 peer-focus-visible:ring-accent ${
                    checked ? 'border-ink bg-ink text-white' : 'border-ink/30'
                  }`}
                  aria-hidden
                >
                  {checked && <Check size={12} strokeWidth={3} />}
                </span>
                <span className="flex-1 font-medium">{o.label ?? o.value}</span>
                <span className="text-xs text-muted">{numberFormat.format(o.count)}</span>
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
