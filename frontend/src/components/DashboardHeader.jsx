function DashboardHeader() {
  return (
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
  )
}

export default DashboardHeader
