import { useState, type FormEvent } from 'react'
import { Icon } from './Icon'
import type { SessionUser } from '../types/chat'
import { loginAccount, registerAccount } from '../services/authApi'

interface AuthScreenProps {
  sessionError: string | null
  onAuthenticated: (user: SessionUser) => void
  onRetrySession: () => void
}

export function AuthScreen({
  sessionError,
  onAuthenticated,
  onRetrySession,
}: AuthScreenProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)
    try {
      const user =
        mode === 'register'
          ? await registerAccount(email, password)
          : await loginAccount(email, password)
      onAuthenticated(user)
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Your account request could not be completed.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="auth-screen">
      <section aria-labelledby="auth-title" className="auth-card">
        <div className="auth-brand">
          <span className="brand-mark">
            <Icon name="sparkles" size={19} />
          </span>
          <span className="brand-name">SoraChat<span>AI</span></span>
        </div>
        <p className="auth-eyebrow">YOUR PRIVATE AI WORKSPACE</p>
        <h1 id="auth-title">
          {mode === 'login' ? 'Welcome back.' : 'Create your account.'}
        </h1>
        <p className="auth-description">
          Your conversations are saved to your account and are not shared with
          other users.
        </p>

        {sessionError && (
          <div className="auth-error" role="alert">
            <span>{sessionError}</span>
            <button onClick={onRetrySession} type="button">
              Retry
            </button>
          </div>
        )}
        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        <form className="auth-form" onSubmit={(event) => void handleSubmit(event)}>
          <label htmlFor="account-email">Email</label>
          <input
            autoComplete="email"
            autoFocus
            id="account-email"
            maxLength={254}
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
          <label htmlFor="account-password">Password</label>
          <input
            autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
            id="account-password"
            maxLength={128}
            minLength={12}
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
          {mode === 'register' && (
            <p className="auth-hint">Use at least 12 characters.</p>
          )}
          <button className="auth-submit" disabled={isSubmitting} type="submit">
            {isSubmitting
              ? 'Please wait…'
              : mode === 'login'
                ? 'Sign in'
                : 'Create account'}
          </button>
        </form>

        <p className="auth-switch">
          {mode === 'login' ? 'New to SoraChat?' : 'Already have an account?'}
          <button
            onClick={() => {
              setMode((current) => (current === 'login' ? 'register' : 'login'))
              setError(null)
            }}
            type="button"
          >
            {mode === 'login' ? 'Create account' : 'Sign in'}
          </button>
        </p>
        <p className="auth-privacy">
          Chats are stored on this server in a local SQLite database. Avoid
          entering sensitive information. Browser-only chats from earlier
          sessions are not imported automatically.
        </p>
      </section>
    </main>
  )
}
