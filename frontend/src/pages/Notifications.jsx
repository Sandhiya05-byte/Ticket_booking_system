import { useEffect, useState } from 'react'
import api from '../api'

export default function Notifications() {
  const [notifications, setNotifications] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api.get('/api/notifications/me')
      .then((response) => {
        if (active) setNotifications(response.data)
      })
      .catch((requestError) => {
        if (active) setError(requestError.response?.data?.detail || 'Could not load notifications')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const markRead = async (id) => {
    try {
      const response = await api.patch(`/api/notifications/${id}/read`)
      setNotifications((current) => current.map((item) => item.id === id ? response.data : item))
      window.dispatchEvent(new Event('notifications-updated'))
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not update notification')
    }
  }

  return (
    <section>
      <h1 className="mb-6 text-3xl font-bold">Notifications</h1>
      {error && <p role="alert" className="mb-4 rounded-md bg-red-50 p-3 text-red-700">{error}</p>}
      {loading ? <p>Loading notifications...</p> : (
        <div className="space-y-3">
          {notifications.map((notification) => (
            <article
              key={notification.id}
              className={`rounded-xl border p-4 ${notification.is_read ? 'border-slate-200 bg-white' : 'border-indigo-200 bg-indigo-50'}`}
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="font-bold">{notification.title}</h2>
                  <p className="mt-1 text-sm text-slate-700">{notification.message}</p>
                  <time className="mt-2 block text-xs text-slate-500">{new Date(notification.created_at).toLocaleString()}</time>
                </div>
                {!notification.is_read && (
                  <button
                    onClick={() => markRead(notification.id)}
                    className="shrink-0 rounded-md border border-indigo-300 px-3 py-1 text-xs font-semibold text-indigo-700 hover:bg-white"
                  >
                    Mark read
                  </button>
                )}
              </div>
            </article>
          ))}
          {notifications.length === 0 && <p className="text-slate-500">No notifications yet.</p>}
        </div>
      )}
    </section>
  )
}
