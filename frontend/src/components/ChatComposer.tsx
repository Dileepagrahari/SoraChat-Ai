import { useRef, type FormEvent, type KeyboardEvent } from 'react'
import { Icon } from './Icon'

interface ChatComposerProps {
  disabled?: boolean
  value: string
  onChange: (value: string) => void
  onSubmit: () => void
}

export function ChatComposer({
  disabled = false,
  value,
  onChange,
  onSubmit,
}: ChatComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const canSubmit = value.trim().length > 0

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!canSubmit || disabled) return
    onSubmit()
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.focus()
    }
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  return (
    <div className="composer-wrap">
      <form className="composer" onSubmit={handleSubmit}>
        <textarea
          aria-label="Message"
          disabled={disabled}
          maxLength={12_000}
          onChange={(event) => {
            onChange(event.target.value)
            event.target.style.height = 'auto'
            event.target.style.height = `${Math.min(event.target.scrollHeight, 180)}px`
          }}
          onKeyDown={handleKeyDown}
          placeholder={disabled ? 'Waiting for the current response…' : 'Message SoraChat...'}
          ref={textareaRef}
          rows={1}
          value={value}
        />
        <div className="composer-toolbar">
          <span className="composer-hint">
            <kbd>Shift</kbd> + <kbd>Enter</kbd> for a new line
          </span>
          <button
            aria-label="Send message"
            className="send-button"
            disabled={!canSubmit || disabled}
            type="submit"
          >
            <Icon name="arrow-up" size={18} />
          </button>
        </div>
      </form>
      <p className="composer-disclaimer">
        Conversations are saved to your account on this server.
      </p>
    </div>
  )
}
