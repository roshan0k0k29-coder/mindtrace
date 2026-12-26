import { useMemo, useState } from 'react'
import { AuthContext } from './AuthContext'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('mindtrace-user') || 'null')
    } catch {
      return null
    }
  })

  const value = useMemo(
    () => ({
      user,
      signIn: (email, name) => {
        const nextUser = { name: name || 'Dr. Alex Rivera', email }
        localStorage.setItem('mindtrace-user', JSON.stringify(nextUser))
        setUser(nextUser)
      },
      signOut: () => {
        localStorage.removeItem('mindtrace-user')
        setUser(null)
      },
    }),
    [user],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
