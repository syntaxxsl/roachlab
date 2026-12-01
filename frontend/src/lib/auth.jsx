import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from './api'
import { clearToken, getToken, setToken } from './token'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [status, setStatus] = useState(() => (getToken() ? 'checking' : 'signed-out'))
  const [session, setSession] = useState(null)

  const signOut = useCallback(() => {
    clearToken()
    setSession(null)
    setStatus('signed-out')
  }, [])

  const verify = useCallback(async () => {
    if (!getToken()) {
      setStatus('signed-out')
      return null
    }
    try {
      const data = await api('/api/auth/me')
      setSession(data)
      setStatus('signed-in')
      return data
    } catch {
      clearToken()
      setSession(null)
      setStatus('signed-out')
      return null
    }
  }, [])

  const signIn = useCallback(async (password) => {
    const data = await api('/api/auth/login', { method: 'POST', body: { password } })
    setToken(data.access_token)
    setSession({ subject: data.user?.subject || 'operator', expires_at: data.expires_at })
    setStatus('signed-in')
    return data
  }, [])

  useEffect(() => {
    verify()
  }, [verify])

  useEffect(() => {
    const handler = () => {
      setSession(null)
      setStatus('signed-out')
    }
    window.addEventListener('roachlab:unauthorized', handler)
    return () => window.removeEventListener('roachlab:unauthorized', handler)
  }, [])

  const value = useMemo(
    () => ({ status, session, signIn, signOut, refresh: verify }),
    [status, session, signIn, signOut, verify],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth, AuthProvider içinde kullanılmalı')
  return context
}
