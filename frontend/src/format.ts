// Small display helpers shared by the components.

const dateFormat = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' })

/** "2026-11-29" -> "29 nov. 2026" */
export function formatDate(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`)
  return Number.isNaN(d.getTime()) ? iso : dateFormat.format(d)
}

/** "CDI | SIVP" -> ["CDI", "SIVP"] (contract: several values joined with " | ") */
export function splitValues(value: string | null | undefined): string[] {
  return value ? value.split(' | ').map((v) => v.trim()).filter(Boolean) : []
}

/** "TND Mois" style salaries: keep the site's text but shorten the unit. */
export function formatSalary(salary: string | null | undefined): string | null {
  if (!salary) return null
  return salary.replace(/\s*TND\s*\/?\s*Mois/i, ' TND/mois').replace(/\s+/g, ' ').trim()
}

/** First letter of the company, for the round "logo". */
export function initial(company: string | null | undefined): string {
  const letter = company?.trim().match(/[\p{L}\p{N}]/u)?.[0]
  return letter ? letter.toUpperCase() : '?'
}

export const numberFormat = new Intl.NumberFormat('fr-FR')
