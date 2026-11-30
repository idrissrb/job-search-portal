/** Choices of the "Date de publication" filter (API parameter posted_within_days). */
export const DATE_CHOICES = [
  { days: undefined, label: 'Toutes les dates' },
  { days: 1, label: 'Dernières 24 h' },
  { days: 7, label: '7 derniers jours' },
  { days: 30, label: '30 derniers jours' },
] as const
