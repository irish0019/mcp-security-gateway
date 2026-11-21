import { formatTimestamp } from './dashboardUtils'

function SystemStatus({ healthy, lastUpdated, onSignOut }) {
  const statusLabel =
    healthy === null
      ? 'Checking System'
      : healthy
        ? 'System Healthy'
        : 'System Unavailable'

  return (
    <section
      aria-label="System status"
      className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200/80 bg-white/80 px-4 py-3 shadow-sm"
    >
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <span
          className={`inline-flex items-center gap-2 text-sm font-semibold ${
            healthy === true ? 'text-emerald-700' : 'text-slate-600'
          }`}
        >
          <span
            className={`size-2.5 rounded-full ${
              healthy === true ? 'bg-emerald-500' : 'bg-slate-400'
            }`}
            aria-hidden="true"
          />
          {statusLabel}
        </span>
        <span className="text-sm text-slate-600">
          Last Updated:{' '}
          <span className="font-medium text-slate-800">
            {formatTimestamp(lastUpdated)}
          </span>
        </span>
      </div>
      <button
        type="button"
        onClick={onSignOut}
        className="text-sm font-semibold text-indigo-700 transition hover:text-indigo-900"
      >
        Sign out
      </button>
    </section>
  )
}

export default SystemStatus
