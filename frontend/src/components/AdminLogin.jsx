function AdminLogin({
  username,
  password,
  error,
  onUsernameChange,
  onPasswordChange,
  onSubmit,
}) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 via-slate-100 to-indigo-50 px-4 py-8 text-slate-900">
      <section className="w-full max-w-md rounded-2xl border border-slate-200/80 bg-white p-7 shadow-xl shadow-slate-900/10 sm:p-9">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-700">
          Enterprise monitoring
        </p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950">
          Admin Dashboard
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Sign in to view the system activity.
        </p>
        <form className="mt-7 space-y-4" onSubmit={onSubmit}>
          <div>
            <label
              htmlFor="admin-username"
              className="mb-1.5 block text-sm font-semibold text-slate-700"
            >
              Username
            </label>
            <input
              autoComplete="username"
              id="admin-username"
              onChange={(event) => onUsernameChange(event.target.value)}
              type="text"
              value={username}
              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100"
              placeholder="Enter your username"
              required
            />
          </div>
          <div>
            <label
              htmlFor="admin-password"
              className="mb-1.5 block text-sm font-semibold text-slate-700"
            >
              Password
            </label>
            <input
              autoComplete="current-password"
              id="admin-password"
              onChange={(event) => onPasswordChange(event.target.value)}
              type="password"
              value={password}
              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100"
              placeholder="Enter your password"
              required
            />
          </div>
          {error && (
            <p role="alert" className="text-sm font-medium text-red-600">
              {error}
            </p>
          )}
          <button
            type="submit"
            className="w-full rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 focus:outline-none focus:ring-4 focus:ring-indigo-200"
          >
            Sign in
          </button>
        </form>
      </section>
    </main>
  )
}

export default AdminLogin
