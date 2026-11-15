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
    <main className="min-h-screen bg-gradient-to-br from-slate-50 via-slate-100 to-indigo-50 px-4 py-8 text-slate-900 sm:px-6 sm:py-10 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="mb-8 border-b border-slate-200/80 pb-6 sm:mb-10 sm:flex sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-700">
              Enterprise monitoring
            </p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              Admin Dashboard
            </h1>
            <p className="mt-2 text-sm text-slate-600">
              Review request activity and policy outcomes.
            </p>
          </div>
          <span className="mt-5 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white/80 px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm sm:mt-0">
            <span className="size-2 rounded-full bg-indigo-500" aria-hidden="true" />
            Request overview
          </span>
        </header>

        <section
          aria-label="Request statistics"
          className="mb-8 grid gap-5 sm:grid-cols-2"
        >
          <article className="relative overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm shadow-slate-900/5 transition-shadow hover:shadow-md sm:p-7">
            <div className="absolute inset-x-0 top-0 h-1 bg-indigo-500" aria-hidden="true" />
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-semibold text-slate-600">Total requests</p>
                <p className="mt-3 text-4xl font-bold tracking-tight text-slate-950">
                  {stats.total_requests ?? 0}
                </p>
              </div>
              <span className="rounded-xl bg-indigo-50 px-3 py-2 text-xs font-bold uppercase tracking-wide text-indigo-700">
                All
              </span>
            </div>
          </article>
          <article className="relative overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm shadow-slate-900/5 transition-shadow hover:shadow-md sm:p-7">
            <div className="absolute inset-x-0 top-0 h-1 bg-rose-500" aria-hidden="true" />
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-semibold text-slate-600">Blocked requests</p>
                <p className="mt-3 text-4xl font-bold tracking-tight text-rose-700">
                  {stats.blocked_requests ?? 0}
                </p>
              </div>
              <span className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-bold uppercase tracking-wide text-rose-700">
                Blocked
              </span>
            </div>
          </article>
        </section>

        <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm shadow-slate-900/5">
          <div className="flex flex-col gap-1 border-b border-slate-200 px-5 py-5 sm:px-6">
            <h2 className="text-lg font-bold text-slate-950">Audit logs</h2>
            <p className="text-sm text-slate-600">
              A detailed record of recent client requests.
            </p>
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
                <thead className="bg-slate-50/90">
                  <tr>
                    {['Timestamp', 'Client', 'Tool', 'Status'].map((heading) => (
                      <th
                        key={heading}
                        scope="col"
                        className="px-6 py-3.5 text-xs font-bold uppercase tracking-wider text-slate-600"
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
                        <tr key={`${log.timestamp}-${log.client_id}-${index}`} className="transition-colors hover:bg-slate-50/80">
                          <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-700">
                            {formatTimestamp(log.timestamp)}
                          </td>
                          <td className="px-6 py-4 text-sm font-medium text-slate-900">
                            {log.client_id ?? 'Unknown'}
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-700">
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
