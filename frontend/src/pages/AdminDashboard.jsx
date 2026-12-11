import { useEffect, useState } from 'react'
import api from '../api'

export default function AdminDashboard() {
  const [metrics, setMetrics] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/api/admin/dashboard')
      .then((response) => setMetrics(response.data))
      .catch((err) => setError(err.response?.data?.detail || 'Could not load dashboard'))
  }, [])

  if (error) return <div className="rounded-md bg-red-50 p-4 text-red-700">{error}</div>
  if (!metrics) return <p>Loading dashboard...</p>

  const cards = [
    ['Total events', metrics.total_events],
    ['Upcoming events', metrics.upcoming_events],
    ['Confirmed bookings', metrics.confirmed_bookings],
    ['Tickets sold', metrics.tickets_sold],
    ['Confirmed revenue', `$${metrics.confirmed_revenue}`],
  ]

  return (
    <div>
      <h1 className="mb-6 text-3xl font-bold">Admin dashboard</h1>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {cards.map(([label, value]) => (
          <article key={label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="mt-2 text-2xl font-bold">{value}</p>
          </article>
        ))}
      </div>
    </div>
  )
}
