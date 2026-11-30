import { ChevronLeft, ChevronRight } from 'lucide-react'
import { pageNumbers } from '../pagination'

interface Props {
  page: number
  pages: number
  onPage: (page: number) => void
}

export default function Pagination({ page, pages, onPage }: Props) {
  if (pages <= 1) return null
  const arrow =
    'grid size-10 place-items-center rounded-full border border-line hover:bg-surface disabled:pointer-events-none disabled:opacity-35'
  return (
    <nav className="mt-10 flex flex-wrap items-center justify-center gap-1.5" aria-label="Pages de résultats">
      <button type="button" className={arrow} disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Page précédente">
        <ChevronLeft size={18} />
      </button>
      {pageNumbers(page, pages).map((p, i) =>
        p === '…' ? (
          <span key={`gap-${i}`} className="px-1 text-muted">
            …
          </span>
        ) : (
          <button
            key={p}
            type="button"
            onClick={() => onPage(p)}
            aria-current={p === page ? 'page' : undefined}
            className={`h-10 min-w-10 rounded-full px-3 text-sm font-semibold ${
              p === page ? 'bg-ink text-white' : 'border border-line hover:bg-surface'
            }`}
          >
            {p}
          </button>
        ),
      )}
      <button type="button" className={arrow} disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label="Page suivante">
        <ChevronRight size={18} />
      </button>
    </nav>
  )
}
