import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import {
  AUTH_CHANGE_EVENT,
  getAuthSnapshot,
  isAuthStorageKey,
} from '../services/tokenStorage'

const AuthSessionContext = createContext(null)

/**
 * Light session mirror of tokenStorage.
 * Does not replace JWT refresh; API calls still read tokens at request time.
 */
export function AuthSessionProvider({ children }) {
  const [snapshot, setSnapshot] = useState(getAuthSnapshot)

  useEffect(() => {
    const sync = (event) => {
      if (
        event.type === 'storage' &&
        event.key != null &&
        !isAuthStorageKey(event.key)
      ) {
        return
      }

      const next = getAuthSnapshot()
      setSnapshot((prev) =>
        prev.isAuthenticated === next.isAuthenticated && prev.subject === next.subject
          ? prev
          : next,
      )
    }

    window.addEventListener(AUTH_CHANGE_EVENT, sync)
    window.addEventListener('storage', sync)
    return () => {
      window.removeEventListener(AUTH_CHANGE_EVENT, sync)
      window.removeEventListener('storage', sync)
    }
  }, [])

  const value = useMemo(
    () => ({
      isAuthenticated: snapshot.isAuthenticated,
      subject: snapshot.subject,
    }),
    [snapshot],
  )

  return (
    <AuthSessionContext.Provider value={value}>
      {children}
    </AuthSessionContext.Provider>
  )
}

export function useAuthSession() {
  const context = useContext(AuthSessionContext)
  if (!context) {
    throw new Error('useAuthSession باید داخل AuthSessionProvider استفاده شود.')
  }
  return context
}
