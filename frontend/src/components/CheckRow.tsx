import { Check } from 'lucide-react'
import { numberFormat } from '../format'

interface Props {
  label: string
  count?: number
  checked: boolean
  onChange: () => void
  type?: 'checkbox' | 'radio'
  name?: string
}

/** One choice of a filter: custom black box (or dot) + label + number of offers. Keyboard accessible. */
export default function CheckRow({ label, count, checked, onChange, type = 'checkbox', name }: Props) {
  return (
    <label
      className={`flex items-center gap-2.5 rounded-lg py-1 text-sm font-medium ${
        count === 0 && !checked ? 'cursor-default text-ink/35' : 'cursor-pointer'
      }`}
    >
      <input
        type={type}
        name={name}
        className="peer sr-only"
        checked={checked}
        onChange={onChange}
        disabled={count === 0 && !checked}  // no offer with this value for the current search
      />
      <span
        className={`grid size-4.5 shrink-0 place-items-center border peer-focus-visible:ring-2 peer-focus-visible:ring-accent ${
          type === 'radio' ? 'rounded-full' : 'rounded-md'
        } ${checked ? 'border-ink bg-ink text-white' : 'border-ink/30 bg-white'}`}
        aria-hidden
      >
        {checked && (type === 'radio' ? <span className="size-1.5 rounded-full bg-white" /> : <Check size={12} strokeWidth={3} />)}
      </span>
      <span className="flex-1">{label}</span>
      {count !== undefined && (
        <span className={`text-xs ${count === 0 && !checked ? 'text-ink/30' : 'text-muted'}`}>{numberFormat.format(count)}</span>
      )}
    </label>
  )
}
