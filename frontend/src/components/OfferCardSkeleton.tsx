/** Grey placeholder card shown while the offers are loading. */
export default function OfferCardSkeleton() {
  return (
    <div className="rounded-card border border-line bg-white p-2" aria-hidden>
      <div className="h-56 animate-pulse rounded-block bg-surface" />
      <div className="flex items-center justify-between px-3 pt-3 pb-2">
        <div className="space-y-2">
          <div className="h-4 w-24 animate-pulse rounded bg-surface" />
          <div className="h-3 w-16 animate-pulse rounded bg-surface" />
        </div>
        <div className="h-10 w-24 animate-pulse rounded-full bg-surface" />
      </div>
    </div>
  )
}
