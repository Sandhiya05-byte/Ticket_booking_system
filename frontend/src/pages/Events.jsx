import { useEffect, useState } from 'react'
import api from '../api'
import { useAuth } from '../useAuth'

export default function Events() {
  const [events, setEvents] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [quantities, setQuantities] = useState({})
  const { user } = useAuth()

  const load = async () => {
    setLoading(true)
    try {
      const response = await api.get('/api/events', { params: search ? { search } : {} })
      setEvents(response.data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    api.get('/api/events')
      .then((response) => setEvents(response.data))
      .finally(() => setLoading(false))
  }, [])

  const book = async (event) => {
    if (!user) return
    setMessage('')
    try {
      await api.post('/api/bookings', {
        event_id: event.id,
        quantity: Number(quantities[event.id] || 1),
      })
      setMessage(`Booked tickets for ${event.name}`)
      await load()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Booking failed')
    }
  }

  return (
    <div>
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-3xl font-bold">Upcoming events</h1>
        <form onSubmit={(e) => { e.preventDefault(); load() }} className="flex gap-2">
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search events" className="rounded-md border border-slate-300 px-3 py-2" />
          <button className="rounded-md bg-slate-900 px-4 py-2 text-white">Search</button>
        </form>
      </div>
      {message && <div className="mb-4 rounded-md bg-indigo-50 p-3 text-sm text-indigo-800">{message}</div>}
      {loading ? <p>Loading events...</p> : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <article key={event.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-indigo-600">{event.category}</p>
              <h2 className="mt-1 text-xl font-bold">{event.name}</h2>
              <p className="mt-2 text-slate-600">{event.venue}</p>
              <p className="mt-1 text-sm text-slate-500">{new Date(event.start_time).toLocaleString()}</p>
              <div className="mt-4 flex items-end justify-between">
                <div><p className="text-lg font-bold">${event.ticket_price}</p><p className="text-sm text-slate-500">{event.available_seats} seats left</p></div>
                {user && <div className="flex gap-2"><input aria-label="Ticket quantity" type="number" min="1" max={event.available_seats} value={quantities[event.id] || 1} onChange={(e) => setQuantities({ ...quantities, [event.id]: e.target.value })} className="w-16 rounded-md border border-slate-300 px-2 py-2" /><button onClick={() => book(event)} className="rounded-md bg-indigo-600 px-3 py-2 text-sm font-medium text-white">Book</button></div>}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
