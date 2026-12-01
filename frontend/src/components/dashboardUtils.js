export function formatTimestamp(timestamp) {
  if (!timestamp) return 'Unknown'

  const date = new Date(timestamp)
  return Number.isNaN(date.getTime()) ? timestamp : date.toLocaleString()
}

export function isBlockedStatus(status) {
  return String(status ?? '').toLowerCase() === 'blocked'
}
