import { useEffect, useState } from 'react'
import api from '../api'

export default function Bookings() {
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const response = await api.get('/api/bookings/me')
      setBookings(response.data)
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not load bookings')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    api.get('/api/bookings/me')
      .then((response) => setBookings(response.data))
      .catch((err) => setMessage(err.response?.data?.detail || 'Could not load bookings'))
      .finally(() => setLoading(false))
  }, [])

  const cancel = async (id) => {
    setMessage('')
    try {
      await api.post(`/api/bookings/${id}/cancel`)
      setMessage('Booking cancelled successfully')
      await load()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Cancellation failed')
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-3xl font-bold">My bookings</h1>
      {message && <div className="mb-4 rounded-md bg-indigo-50 p-3 text-sm text-indigo-800">{message}</div>}
      {loading ? <p>Loading bookings...</p> : (
        <div className="space-y-4">
          {bookings.map((booking) => (
            <article key={booking.id} className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row">
              <div>
                <p className="text-sm text-slate-500">Booking #{booking.id}</p>
                <p className="mt-1 font-bold">{booking.quantity} ticket(s) for event #{booking.event_id}</p>
                {booking.seat_labels?.length > 0 && <p className="mt-1 text-sm text-slate-600">Seats: {booking.seat_labels.join(', ')}</p>}
                <p className="mt-1 text-slate-600">Total: ${booking.total_price}</p>
                {booking.payment_method && <p className="mt-1 text-sm text-slate-500">Payment: {booking.payment_method.replace('demo_', '').toUpperCase()} (demo) · {booking.payment_status}</p>}
                <p className={`mt-2 inline-block rounded-full px-2 py-1 text-xs font-medium ${booking.status === 'cancelled' ? 'bg-slate-100 text-slate-600' : 'bg-emerald-50 text-emerald-700'}`}>{booking.status}</p>
              </div>
              {booking.status !== 'cancelled' && <button onClick={() => cancel(booking.id)} className="self-start rounded-md border border-red-300 px-3 py-2 text-sm font-medium text-red-700 hover:bg-red-50">Cancel</button>}
            </article>
          ))}
          {bookings.length === 0 && <p className="text-slate-500">No bookings yet.</p>}
        </div>
      )}
    </div>
  )
}
