import { useEffect, useMemo, useState } from 'react'
import api from './api'
import { AuthContext } from './authContext'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('access_token')))

  useEffect(() => {
    const token = localStorage.getItem('access_token')
    if (!token) {
      return
    }
    api.get('/api/users/me')
      .then((response) => setUser(response.data))
      .catch(() => localStorage.removeItem('access_token'))
      .finally(() => setLoading(false))
  }, [])

  const login = async (email, password) => {
    const response = await api.post('/api/auth/login', new URLSearchParams({
      username: email,
      password,
    }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    localStorage.setItem('access_token', response.data.access_token)
    const me = await api.get('/api/users/me')
    setUser(me.data)
  }

  const register = async (payload) => {
    await api.post('/api/auth/register', payload)
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    setUser(null)
  }

  const value = useMemo(() => ({
    user,
    loading,
    login,
    register,
    logout,
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

