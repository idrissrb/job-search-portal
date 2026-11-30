import { useCallback } from 'react'
import { useSearchParams } from 'react-router'

/** The offer shown in the details panel lives in the URL (?offre=keejob:250476): shareable, Back closes it. */
export function useOpenOffer() {
  const [params, setParams] = useSearchParams()
  const openId = params.get('offre')

  const open = useCallback(
    (id: string) =>
      setParams((current) => {
        const next = new URLSearchParams(current)
        next.set('offre', id)
        return next
      }),
    [setParams],
  )

  const close = useCallback(
    () =>
      setParams((current) => {
        const next = new URLSearchParams(current)
        next.delete('offre')
        return next
      }),
    [setParams],
  )

  return { openId, open, close }
}
