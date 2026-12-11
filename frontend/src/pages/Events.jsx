import { useEffect, useState } from 'react'
import api from '../api'
import { useAuth } from '../useAuth'

const seatClasses = {
  available: 'border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100',
  booked: 'cursor-not-allowed border-slate-300 bg-slate-200 text-slate-500',
  selected: 'border-violet-700 bg-violet-600 text-white',
}

export default function Events() {
  const [events, setEvents] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedEvent, setSelectedEvent] = useState(null)
  const [seats, setSeats] = useState([])
  const [selectedSeatIds, setSelectedSeatIds] = useState([])
  const [paymentMethod, setPaymentMethod] = useState('demo_card')
  const [booking, setBooking] = useState(false)
  const [notice, setNotice] = useState('')
  const [confirmation, setConfirmation] = useState(null)
  const { user } = useAuth()

  useEffect(() => {
    api.get('/api/events')
      .then((response) => setEvents(response.data))
      .catch(() => setError('Could not load events. Check that the backend is running.'))
      .finally(() => setLoading(false))
  }, [])

  const searchEvents = async (event) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const response = await api.get('/api/events', {
        params: search.trim() ? { search: search.trim() } : {},
      })
      setEvents(response.data)
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not search events')
    } finally {
      setLoading(false)
    }
  }

  const openSeatMap = async (event) => {
    if (!user) {
      setNotice('Log in or register before booking tickets.')
      return
    }
    setNotice('')
    setConfirmation(null)
    setSelectedEvent(event)
    setSelectedSeatIds([])
    try {
      const response = await api.get(`/api/events/${event.id}/seats`)
      setSeats(response.data)
    } catch (requestError) {
      setNotice(requestError.response?.data?.detail || 'Could not load the seat map')
      setSelectedEvent(null)
    }
  }

  const toggleSeat = (seat) => {
    if (seat.status !== 'available') return
    setSelectedSeatIds((current) => (
      current.includes(seat.id)
        ? current.filter((id) => id !== seat.id)
        : [...current, seat.id]
    ))
  }

  const confirmBooking = async () => {
    if (!selectedEvent || selectedSeatIds.length === 0) return
    setBooking(true)
    setNotice('')
    try {
      const response = await api.post('/api/bookings', {
        event_id: selectedEvent.id,
        seat_ids: selectedSeatIds,
        payment_method: paymentMethod,
      })
      setConfirmation(response.data)
      setSelectedSeatIds([])
      const updatedSeats = await api.get(`/api/events/${selectedEvent.id}/seats`)
      setSeats(updatedSeats.data)
      window.dispatchEvent(new Event('notifications-updated'))
    } catch (requestError) {
      setNotice(requestError.response?.data?.detail || 'Booking could not be completed')
      const updatedSeats = await api.get(`/api/events/${selectedEvent.id}/seats`)
      setSeats(updatedSeats.data)
    } finally {
      setBooking(false)
    }
  }

  const seatRows = seats.reduce((rows, seat) => {
    rows[seat.row_label] = [...(rows[seat.row_label] || []), seat]
    return rows
  }, {})

  return (
    <div>
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-indigo-600">Find your next experience</p>
          <h1 className="text-3xl font-bold">Upcoming events</h1>
        </div>
        <form onSubmit={searchEvents} className="flex gap-2">
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search name, venue, category"
            className="min-w-0 rounded-md border border-slate-300 px-3 py-2"
          />
          <button className="rounded-md bg-slate-900 px-4 py-2 text-white">Search</button>
        </form>
      </div>

      {notice && <div role="status" className="mb-4 rounded-md bg-indigo-50 p-3 text-sm text-indigo-800">{notice}</div>}
      {error && <div role="alert" className="mb-4 rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? <p>Loading events...</p> : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <article key={event.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-indigo-600">{event.category}</p>
              <h2 className="mt-1 text-xl font-bold">{event.name}</h2>
              <p className="mt-2 text-slate-600">{event.venue}</p>
              <p className="mt-1 text-sm text-slate-500">{new Date(event.start_time).toLocaleString()}</p>
              <div className="mt-4 flex items-end justify-between gap-2">
                <div>
                  <p className="text-lg font-bold">₹{event.ticket_price}</p>
                  <p className="text-sm text-slate-500">{event.available_seats} seats left</p>
                </div>
                <button
                  onClick={() => openSeatMap(event)}
                  disabled={event.available_seats === 0}
                  className="rounded-md bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:bg-slate-400"
                >
                  Choose seats
                </button>
              </div>
            </article>
          ))}
          {events.length === 0 && <p className="text-slate-500">No upcoming events match your search.</p>}
        </div>
      )}

      {selectedEvent && (
        <div className="fixed inset-0 z-20 overflow-y-auto bg-slate-950/50 p-3 sm:p-8">
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="seat-dialog-title"
            className="mx-auto my-4 max-w-3xl rounded-2xl bg-white p-5 shadow-xl sm:p-7"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-indigo-600">{selectedEvent.venue}</p>
                <h2 id="seat-dialog-title" className="text-2xl font-bold">{selectedEvent.name}</h2>
                <p className="mt-1 text-sm text-slate-500">Select seats, then choose a demo payment method.</p>
              </div>
              <button
                aria-label="Close seat selection"
                onClick={() => setSelectedEvent(null)}
                className="rounded-md px-3 py-1 text-xl text-slate-500 hover:bg-slate-100"
              >
                ×
              </button>
            </div>

            {confirmation ? (
              <div className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50 p-5">
                <p className="font-bold text-emerald-800">Booking confirmed</p>
                <p className="mt-2 text-sm text-emerald-900">
                  Seats {confirmation.seat_labels.join(', ')} · Total ₹{confirmation.total_price}
                </p>
                <p className="mt-1 text-sm text-emerald-800">
                  Demo payment succeeded. No money was charged. Your in-app notification is saved.
                </p>
                <button
                  onClick={() => setSelectedEvent(null)}
                  className="mt-4 rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white"
                >
                  Done
                </button>
              </div>
            ) : (
              <>
                <div className="my-6 rounded-t-[50%] border-t-8 border-slate-300 py-2 text-center text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">
                  Stage / Screen
                </div>
                <div className="space-y-2 overflow-x-auto pb-2">
                  {Object.entries(seatRows).map(([row, rowSeats]) => (
                    <div key={row} className="flex min-w-max items-center justify-center gap-2">
                      <span className="w-5 text-sm font-bold text-slate-500">{row}</span>
                      {rowSeats.map((seat) => {
                        const selected = selectedSeatIds.includes(seat.id)
                        const status = selected ? 'selected' : seat.status
                        return (
                          <button
                            key={seat.id}
                            type="button"
                            aria-label={`Seat ${seat.label} ${status}`}
                            aria-pressed={selected}
                            disabled={seat.status === 'booked'}
                            onClick={() => toggleSeat(seat)}
                            className={`h-9 w-9 rounded-t-lg border text-xs font-semibold transition-colors ${seatClasses[status]}`}
                          >
                            {seat.seat_number}
                          </button>
                        )
                      })}
                      <span className="w-5 text-sm font-bold text-slate-500">{row}</span>
                    </div>
                  ))}
                </div>
                <div className="my-5 flex flex-wrap justify-center gap-4 text-xs text-slate-600">
                  <span className="flex items-center gap-2"><i className="h-4 w-4 rounded border border-emerald-300 bg-emerald-50" />Available</span>
                  <span className="flex items-center gap-2"><i className="h-4 w-4 rounded border border-violet-700 bg-violet-600" />Selected</span>
                  <span className="flex items-center gap-2"><i className="h-4 w-4 rounded border border-slate-300 bg-slate-200" />Booked</span>
                </div>
                <div className="grid gap-4 border-t border-slate-200 pt-5 sm:grid-cols-2">
                  <div>
                    <label htmlFor="demo-payment" className="mb-1 block text-sm font-semibold">Payment method</label>
                    <select
                      id="demo-payment"
                      value={paymentMethod}
                      onChange={(event) => setPaymentMethod(event.target.value)}
                      className="w-full rounded-md border border-slate-300 px-3 py-2"
                    >
                      <option value="demo_card">Card (demo)</option>
                      <option value="demo_upi">UPI (demo)</option>
                    </select>
                    <p className="mt-2 text-xs text-amber-700">Demo checkout only—do not enter card or UPI details. No real payment is processed.</p>
                  </div>
                  <div className="sm:text-right">
                    <p className="text-sm text-slate-600">{selectedSeatIds.length} seat(s) selected</p>
                    <p className="text-xl font-bold">Total: ₹{(Number(selectedEvent.ticket_price) * selectedSeatIds.length).toFixed(2)}</p>
                    <button
                      disabled={booking || selectedSeatIds.length === 0}
                      onClick={confirmBooking}
                      className="mt-2 w-full rounded-md bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300 sm:w-auto"
                    >
                      {booking ? 'Processing demo payment…' : 'Confirm booking'}
                    </button>
                  </div>
                </div>
                {notice && <p role="alert" className="mt-3 rounded-md bg-red-50 p-3 text-sm text-red-700">{notice}</p>}
              </>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
