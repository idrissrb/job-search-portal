// Calls to the portal API (src/app/api.py). In development Vite forwards /api to FastAPI (vite.config.ts);
// in production FastAPI serves this site itself, so the same relative URLs work everywhere.
import type { FilterOptions, Meta, OfferDetail, OfferPage, Stats } from './types'

export type SortOrder = 'recent' | 'deadline' | 'relevance'

/** What the user asked for on the Offers page (same names as the API query parameters). */
export interface OfferQuery {
  q?: string
  domain?: string[]
  governorate?: string[]
  contract?: string[]
  source?: string[]
  experience?: string[]
  education?: string[]
  work_mode?: string[]
  posted_within_days?: number
  salary_shown?: boolean
  sort?: SortOrder
  page?: number
  page_size?: number
}

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** OfferQuery -> URLSearchParams; lists become repeated parameters (?contract=CDI&contract=SIVP). */
export function toSearchParams(query: OfferQuery): URLSearchParams {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === '' || value === false) continue
    if (Array.isArray(value)) value.forEach((v) => params.append(key, String(v)))
    else params.set(key, String(value))
  }
  return params
}

async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal, headers: { Accept: 'application/json' } })
  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json()
      message = typeof body.detail === 'string' ? body.detail : message
    } catch {
      /* not JSON: keep the status text */
    }
    throw new ApiError(response.status, message)
  }
  return (await response.json()) as T
}

export const api = {
  meta: (signal?: AbortSignal) => get<Meta>('/api/meta', signal),
  offers: (query: OfferQuery, signal?: AbortSignal) =>
    get<OfferPage>(`/api/offers?${toSearchParams(query)}`, signal),
  offer: (id: string, signal?: AbortSignal) => get<OfferDetail>(`/api/offers/${encodeURIComponent(id)}`, signal),
  /** Values of every filter with their number of offers for the current search (sort and page ignored). */
  filters: (query: OfferQuery = {}, signal?: AbortSignal) => {
    const { sort: _sort, page: _page, page_size: _size, ...filters } = query
    return get<FilterOptions>(`/api/filters?${toSearchParams(filters)}`, signal)
  },
  stats: (days = 30, signal?: AbortSignal) => get<Stats>(`/api/stats?days=${days}`, signal),
}
