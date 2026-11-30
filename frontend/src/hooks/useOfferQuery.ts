import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router'
import type { OfferQuery, SortOrder } from '../api/client'

/** Filters that hold several values (?contract=CDI&contract=SIVP). Same names as the API parameters. */
export const LIST_KEYS = ['domain', 'governorate', 'contract', 'source', 'experience', 'education', 'work_mode'] as const
export type ListKey = (typeof LIST_KEYS)[number]

const SORTS: SortOrder[] = ['recent', 'deadline', 'relevance']

/** The URL is the single source of truth: shareable links, and the browser Back button works. */
export function parseQuery(params: URLSearchParams): OfferQuery {
  const query: OfferQuery = {}
  const q = params.get('q')?.trim()
  if (q) query.q = q
  for (const key of LIST_KEYS) {
    const values = params.getAll(key).filter(Boolean)
    if (values.length) query[key] = values
  }
  const days = Number(params.get('posted_within_days'))
  if (Number.isInteger(days) && days > 0) query.posted_within_days = days
  if (params.get('salary_shown') === 'true') query.salary_shown = true
  const sort = params.get('sort') as SortOrder | null
  if (sort && SORTS.includes(sort)) query.sort = sort
  const page = Number(params.get('page'))
  if (Number.isInteger(page) && page > 1) query.page = page
  return query
}

/** Sort used when none is chosen: relevance while searching words, most recent otherwise. */
export function effectiveSort(query: OfferQuery): SortOrder {
  return query.sort ?? (query.q ? 'relevance' : 'recent')
}

/** Number of active filters (search words, sort and page not counted). */
export function countFilters(query: OfferQuery): number {
  return (
    LIST_KEYS.reduce((n, key) => n + (query[key]?.length ?? 0), 0) +
    (query.posted_within_days ? 1 : 0) +
    (query.salary_shown ? 1 : 0)
  )
}

export function useOfferQuery() {
  const [params, setParams] = useSearchParams()
  const query = useMemo(() => parseQuery(params), [params])

  /** Change some filters; any change other than the page goes back to page 1. */
  const update = useCallback(
    (changes: Partial<OfferQuery>, options: { replace?: boolean } = {}) => {
      setParams(
        (current) => {
          const next = { ...parseQuery(current), ...changes }
          if (!('page' in changes)) delete next.page
          const out = new URLSearchParams()
          if (next.q) out.set('q', next.q)
          for (const key of LIST_KEYS) next[key]?.forEach((v) => out.append(key, v))
          if (next.posted_within_days) out.set('posted_within_days', String(next.posted_within_days))
          if (next.salary_shown) out.set('salary_shown', 'true')
          if (next.sort) out.set('sort', next.sort)
          if (next.page && next.page > 1) out.set('page', String(next.page))
          // keep the open offer (?offre=…) when it is not the thing being changed
          const open = current.get('offre')
          if (open) out.set('offre', open)
          return out
        },
        { replace: options.replace },
      )
    },
    [setParams],
  )

  const toggle = useCallback(
    (key: ListKey, value: string) => {
      const values = query[key] ?? []
      update({ [key]: values.includes(value) ? values.filter((v) => v !== value) : [...values, value] })
    },
    [query, update],
  )

  const clear = useCallback(() => setParams(new URLSearchParams()), [setParams])

  return { query, update, toggle, clear }
}
