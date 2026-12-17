import { createContext, useContext, useEffect, useState } from 'react'
import { authAPI } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('fixmate_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('fixmate_token'))
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('fixmate_token')))

  useEffect(() => {
    let active = true
    if (!token) {
      setLoading(false)
      return
    }
    authAPI
      .me()
      .then((res) => {
        if (active) {
          setUser(res.data)
          localStorage.setItem('fixmate_user', JSON.stringify(res.data))
        }
      })
      .catch(() => {
        if (active) {
          localStorage.removeItem('fixmate_token')
          localStorage.removeItem('fixmate_user')
          setToken(null)
          setUser(null)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [token])

  const login = async (usernameOrEmail, password) => {
    const res = await authAPI.login({ username_or_email: usernameOrEmail, password })
    const { access_token, user: u } = res.data
    localStorage.setItem('fixmate_token', access_token)
    localStorage.setItem('fixmate_user', JSON.stringify(u))
    setToken(access_token)
    setUser(u)
    return res.data
  }

  const register = async (username, email, password) => {
    const res = await authAPI.register({ username, email, password })
    const { access_token, user: u } = res.data
    localStorage.setItem('fixmate_token', access_token)
    localStorage.setItem('fixmate_user', JSON.stringify(u))
    setToken(access_token)
    setUser(u)
    return res.data
  }

  const logout = async () => {
    try {
      await authAPI.logout()
    } catch {
      // Clear local session even if server unreachable
    } finally {
      localStorage.removeItem('fixmate_token')
      localStorage.removeItem('fixmate_user')
      setToken(null)
      setUser(null)
    }
  }

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
