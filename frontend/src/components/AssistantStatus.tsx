import { Icon } from './Icon'

export type AssistantStatusKind = 'loading' | 'error'

interface AssistantStatusProps {
  status: AssistantStatusKind
  errorMessage?: string
  onRetry?: () => void
}

export function AssistantStatus({
  status,
  errorMessage,
  onRetry,
}: AssistantStatusProps) {
  if (status === 'loading') {
    return (
      <div aria-live="polite" className="assistant-state">
        <div className="assistant-avatar">
          <Icon name="sparkles" size={16} />
        </div>
        <div className="assistant-state-content">
          <span className="assistant-label">Sora</span>
          <span className="typing-indicator" aria-label="Sora is thinking">
            <i />
            <i />
            <i />
          </span>
        </div>
      </div>
    )
  }

  if (status === 'error') {
    return (
      <div aria-live="assertive" className="assistant-error">
        <Icon name="close" size={16} />
        <span>{errorMessage ?? 'Something went wrong. Please try again.'}</span>
        {onRetry && (
          <button className="retry-button" onClick={onRetry} type="button">
            Retry
          </button>
        )}
      </div>
    )
  }

  return null
}
