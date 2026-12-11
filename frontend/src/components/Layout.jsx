import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../useAuth'

export default function Layout() {
  const { user, logout } = useAuth()
  const linkClass = ({ isActive }) =>
    `rounded-md px-3 py-2 text-sm font-medium ${isActive ? 'bg-indigo-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="text-lg font-bold text-indigo-700">Ticketly</Link>
          <div className="flex items-center gap-1">
            {user ? (
              <>
                <NavLink to="/" className={linkClass}>Events</NavLink>
                <NavLink to="/bookings" className={linkClass}>My bookings</NavLink>
                {user.role === 'admin' && <NavLink to="/admin" className={linkClass}>Admin</NavLink>}
                <button onClick={logout} className="ml-2 rounded-md border border-slate-300 px-3 py-2 text-sm hover:bg-slate-100">Log out</button>
              </>
            ) : (
              <>
                <NavLink to="/login" className={linkClass}>Log in</NavLink>
                <NavLink to="/register" className={linkClass}>Register</NavLink>
              </>
            )}
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}
