const euros = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })

/** 1250 -> "12,50 €" */
export function formatCents(cents) {
  return euros.format(cents / 100)
}

/** 1250 -> "12,50", for the amount input */
export function centsToInput(cents) {
  return (cents / 100).toFixed(2).replace('.', ',')
}

const pad = (number) => String(number).padStart(2, '0')

/** Today in the user's time zone, as "YYYY-MM-DD" */
export function today() {
  const now = new Date()
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

const days = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

const months = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' })

function parseDay(isoDate) {
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(year, month - 1, day)
}

/** "2026-12-01" -> "Tue, 1 Dec 2026" */
export function formatDay(isoDate) {
  return isoDate === today() ? 'Today' : days.format(parseDay(isoDate))
}

/** "2026-12-01" -> "December 2026" */
export function formatMonth(isoDate) {
  return months.format(parseDay(isoDate))
}

/** Label of the statistics period that starts on `start`. */
export function formatPeriod(start, granularity) {
  const [year, month, day] = start.split('-')
  if (granularity === 'year') return year
  if (granularity === 'month') return formatMonth(start)
  if (granularity === 'day') return `${day}.${month}.${year}`
  const sunday = parseDay(start)
  sunday.setDate(sunday.getDate() + 6)
  return `${day}.${month}–${pad(sunday.getDate())}.${pad(sunday.getMonth() + 1)}`
}
