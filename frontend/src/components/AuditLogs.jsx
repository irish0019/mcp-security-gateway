import { formatTimestamp, isBlockedStatus } from './dashboardUtils'

function AuditLogs({ logs, loading, error }) {
  return (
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
                {['Timestamp', 'Client', 'Tool', 'Status', 'Reason'].map((heading) => (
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
                  <td colSpan="5" className="px-6 py-10 text-center text-slate-500">
                    No audit logs found.
                  </td>
                </tr>
              ) : (
                logs.map((log, index) => {
                  const blocked = isBlockedStatus(log.status)
                  return (
                    <tr
                      key={`${log.timestamp}-${log.client_id}-${index}`}
                      className="transition-colors hover:bg-slate-50/80"
                    >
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
                      <td className="px-6 py-4 text-sm text-slate-700">
                        {log.reason ?? '—'}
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
  )
}

export default AuditLogs
