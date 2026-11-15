import { useEffect, useState } from 'react'
import AdminLogin from './components/AdminLogin'
import AuditLogs from './components/AuditLogs'
import DashboardHeader from './components/DashboardHeader'
import RequestStats from './components/RequestStats'
import SystemStatus from './components/SystemStatus'

const API_BASE_URL = 'http://localhost:8000'

function App() {
  const [apiKey, setApiKey] = useState('')
  const [isLoggedIn, setIsLoggedIn] = useState(false)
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

  useEffect(() => {
    if (!isLoggedIn) return undefined

    const controller = new AbortController()

    async function fetchDashboardData() {
      setLoading(true)
      setError('')
      setSystemHealthy(null)
      try {
        const requestOptions = {
          headers: { 'x-api-key': apiKey },
          signal: controller.signal,
        }
        const [logsResponse, statsResponse, healthResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/logs`, requestOptions),
          fetch(`${API_BASE_URL}/api/stats`, requestOptions),
          fetch(`${API_BASE_URL}/api/health`, requestOptions),
        ])

        if (logsResponse.status === 401 || statsResponse.status === 401) {
          setLoginError('That Admin Key is invalid. Please try again.')
          setIsLoggedIn(false)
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
  }, [apiKey, isLoggedIn])

  function handleLogin(event) {
    event.preventDefault()
    const enteredKey = apiKey.trim()
    if (!enteredKey) {
      setLoginError('Enter your Admin Key to continue.')
      return
    }

    setApiKey(enteredKey)
    setLoginError('')
    setIsLoggedIn(true)
  }

  function handleSignOut() {
    setIsLoggedIn(false)
    setApiKey('')
    setLoginError('')
  }

  if (!isLoggedIn) {
    return (
      <AdminLogin
        apiKey={apiKey}
        error={loginError}
        onApiKeyChange={setApiKey}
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
