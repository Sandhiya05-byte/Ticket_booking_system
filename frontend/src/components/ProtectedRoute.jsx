import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../useAuth'

export function ProtectedRoute({ adminOnly = false }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="text-center">Loading...</div>
  if (!user) return <Navigate to="/login" replace />
  if (adminOnly && user.role !== 'admin') return <Navigate to="/" replace />
  return <Outlet />
}
