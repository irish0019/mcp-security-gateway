function RequestStats({ stats }) {
  return (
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
  )
}

export default RequestStats
