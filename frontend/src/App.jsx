import { useEffect, useState } from 'react'
import AdminLogin from './components/AdminLogin'
import AuditLogs from './components/AuditLogs'
import DashboardHeader from './components/DashboardHeader'
import RequestStats from './components/RequestStats'
import SystemStatus from './components/SystemStatus'

const API_BASE_URL = 'http://localhost:8000'
const SESSION_TOKEN_KEY = 'admin_access_token'

function App() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [accessToken, setAccessToken] = useState(
    () => sessionStorage.getItem(SESSION_TOKEN_KEY) ?? '',
  )
  const [loginError, setLoginError] = useState('')
  const [logs, setLogs] = useState([])
  const [stats, setStats] = useState({
    total_requests: 0,
    blocked_requests: 0,
    last_execution: null,
  })
  const [systemHealthy, setSystemHealthy] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const isLoggedIn = Boolean(accessToken)

  useEffect(() => {
    if (!isLoggedIn) return undefined

    const controller = new AbortController()

    async function fetchDashboardData() {
      setLoading(true)
      setError('')
      setSystemHealthy(null)
      try {
        const requestOptions = {
          headers: { Authorization: `Bearer ${accessToken}` },
          signal: controller.signal,
        }
        const [logsResponse, statsResponse, healthResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/logs`, requestOptions),
          fetch(`${API_BASE_URL}/api/stats`, requestOptions),
          fetch(`${API_BASE_URL}/api/health`, { signal: controller.signal }),
        ])

        if (
          logsResponse.status === 401 ||
          statsResponse.status === 401 ||
          healthResponse.status === 401
        ) {
          setLoginError('Your session expired. Please sign in again.')
          sessionStorage.removeItem(SESSION_TOKEN_KEY)
          setAccessToken('')
          return
        }

        if (!logsResponse.ok || !statsResponse.ok) {
          throw new Error('The admin API returned an error.')
        }

        const [nextLogs, nextStats] = await Promise.all([
          logsResponse.json(),
          statsResponse.json(),
        ])

        setLogs(Array.isArray(nextLogs) ? nextLogs : [])
        setStats(nextStats)
        setSystemHealthy(healthResponse.status === 200)
      } catch (requestError) {
        if (requestError.name !== 'AbortError') {
          setSystemHealthy(false)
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
  }, [accessToken, isLoggedIn])

  async function handleLogin(event) {
    event.preventDefault()
    setLoginError('')
    try {
      const response = await fetch(`${API_BASE_URL}/api/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      })

      if (response.status === 401) {
        setLoginError('Invalid username or password. Please try again.')
        return
      }

      if (!response.ok) {
        throw new Error('The admin API returned an error.')
      }

      const tokenResponse = await response.json()
      if (!tokenResponse.access_token) {
        throw new Error('The admin API did not return an access token.')
      }

      sessionStorage.setItem(SESSION_TOKEN_KEY, tokenResponse.access_token)
      setAccessToken(tokenResponse.access_token)
      setPassword('')
    } catch {
      setLoginError('Unable to sign in. Ensure the API is running on port 8000.')
    }
  }

  function handleSignOut() {
    sessionStorage.removeItem(SESSION_TOKEN_KEY)
    setAccessToken('')
    setPassword('')
    setLoginError('')
  }

  if (!isLoggedIn) {
    return (
      <AdminLogin
        username={username}
        password={password}
        error={loginError}
        onUsernameChange={setUsername}
        onPasswordChange={setPassword}
        onSubmit={handleLogin}
      />
    )
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 via-slate-100 to-indigo-50 px-4 py-8 text-slate-900 sm:px-6 sm:py-10 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <SystemStatus
          healthy={systemHealthy}
          lastUpdated={stats.last_execution}
          onSignOut={handleSignOut}
        />
        <DashboardHeader />
        <RequestStats stats={stats} />
        <AuditLogs logs={logs} loading={loading} error={error} />
      </div>
    </main>
  )
}

export default App
