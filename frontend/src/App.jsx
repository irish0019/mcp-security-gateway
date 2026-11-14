import { useEffect, useState } from 'react'

const API_BASE_URL = 'http://localhost:8000'

function isBlockedStatus(status) {
  const normalizedStatus = String(status ?? '').toLowerCase()
  return (
    normalizedStatus.includes('blocked') ||
    normalizedStatus.includes('rejected') ||
    normalizedStatus.includes('rate limit')
  )
}

function formatTimestamp(timestamp) {
  if (!timestamp) return 'Unknown'

  const date = new Date(timestamp)
  return Number.isNaN(date.getTime())
    ? timestamp
    : date.toLocaleString()
}

function App() {
  const [logs, setLogs] = useState([])
  const [stats, setStats] = useState({
    total_requests: 0,
    blocked_requests: 0,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function fetchDashboardData() {
      try {
        const [logsResponse, statsResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/logs`, { signal: controller.signal }),
          fetch(`${API_BASE_URL}/api/stats`, { signal: controller.signal }),
        ])

        if (!logsResponse.ok || !statsResponse.ok) {
          throw new Error('The admin API returned an error.')
        }

        const [nextLogs, nextStats] = await Promise.all([
          logsResponse.json(),
          statsResponse.json(),
        ])

        setLogs(Array.isArray(nextLogs) ? nextLogs : [])
        setStats(nextStats)
      } catch (requestError) {
        if (requestError.name !== 'AbortError') {
          setError('Unable to load dashboard data. Ensure the API is running on port 8000.')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    fetchDashboardData()
    return () => controller.abort()
  }, [])

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <header className="mb-8">
          <p className="text-sm font-semibold uppercase tracking-wider text-indigo-600">
            Enterprise Monitoring
          </p>
          <h1 className="mt-1 text-3xl font-bold text-slate-950">Admin Dashboard</h1>
        </header>

        <section
          aria-label="Request statistics"
          className="mb-8 grid gap-4 sm:grid-cols-2"
        >
          <article className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Total requests</p>
            <p className="mt-2 text-4xl font-bold text-slate-950">
              {stats.total_requests ?? 0}
            </p>
          </article>
          <article className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Blocked requests</p>
            <p className="mt-2 text-4xl font-bold text-red-600">
              {stats.blocked_requests ?? 0}
            </p>
          </article>
        </section>

        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-200 px-6 py-4">
            <h2 className="text-lg font-semibold text-slate-950">Audit logs</h2>
          </div>

          {loading && (
            <p className="px-6 py-10 text-center text-slate-500">Loading audit logs...</p>
          )}

          {!loading && error && (
            <p className="px-6 py-10 text-center text-red-600">{error}</p>
          )}

          {!loading && !error && (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left">
                <thead className="bg-slate-50">
                  <tr>
                    {['Timestamp', 'Client', 'Tool', 'Status'].map((heading) => (
                      <th
                        key={heading}
                        scope="col"
                        className="px-6 py-3 text-xs font-semibold uppercase tracking-wider text-slate-500"
                      >
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {logs.length === 0 ? (
                    <tr>
                      <td colSpan="4" className="px-6 py-10 text-center text-slate-500">
                        No audit logs found.
                      </td>
                    </tr>
                  ) : (
                    logs.map((log, index) => {
                      const blocked = isBlockedStatus(log.status)
                      return (
                        <tr key={`${log.timestamp}-${log.client_id}-${index}`}>
                          <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">
                            {formatTimestamp(log.timestamp)}
                          </td>
                          <td className="px-6 py-4 text-sm font-medium text-slate-900">
                            {log.client_id ?? 'Unknown'}
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-600">
                            {log.tool_name ?? 'Unknown'}
                          </td>
                          <td
                            className={`px-6 py-4 text-sm font-semibold ${
                              blocked ? 'text-red-600' : 'text-emerald-600'
                            }`}
                          >
                            {log.status ?? 'Unknown'}
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </main>
  )
}

export default App
