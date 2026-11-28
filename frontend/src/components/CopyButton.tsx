import { useState } from 'react'

interface CopyButtonProps {
  text: string
  label: string
  className?: string
}

export function CopyButton({ text, label, className }: CopyButtonProps) {
  const [status, setStatus] = useState<'idle' | 'copied' | 'failed'>('idle')

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setStatus('copied')
    } catch {
      setStatus('failed')
    }
  }

  return (
    <span className="copy-control">
      <button
        aria-label={label}
        className={className ?? 'message-action'}
        onClick={() => void handleCopy()}
        type="button"
      >
        {status === 'copied' ? 'Copied' : status === 'failed' ? 'Copy failed' : 'Copy'}
      </button>
      <span aria-live="polite" className="visually-hidden">
        {status === 'copied' ? 'Copied to clipboard.' : status === 'failed' ? 'Could not copy.' : ''}
      </span>
    </span>
  )
}
