export function formatTimestamp(timestamp) {
  if (!timestamp) return 'Unknown'

  const date = new Date(timestamp)
  return Number.isNaN(date.getTime()) ? timestamp : date.toLocaleString()
}

export function isBlockedStatus(status) {
  const normalizedStatus = String(status ?? '').toLowerCase()
  return (
    normalizedStatus.includes('blocked') ||
    normalizedStatus.includes('rejected') ||
    normalizedStatus.includes('rate limit')
  )
}
