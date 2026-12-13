const euros = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })

/** 1250 -> "12,50 €" */
export function formatCents(cents) {
  return euros.format(cents / 100)
}

/** 1250 -> "12,50", for the amount input */
export function centsToInput(cents) {
  return (cents / 100).toFixed(2).replace('.', ',')
}

/** Today in the user's time zone, as "YYYY-MM-DD" */
export function today() {
  const now = new Date()
  const pad = (number) => String(number).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

const days = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

/** "2026-12-01" -> "Tue, 1 Dec 2026" */
export function formatDay(isoDate) {
  if (isoDate === today()) return 'Today'
  const [year, month, day] = isoDate.split('-').map(Number)
  return days.format(new Date(year, month - 1, day))
}
