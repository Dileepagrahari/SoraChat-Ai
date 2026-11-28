import { useEffect, useRef, useState } from 'react'
import { AssistantStatus } from '../../components/AssistantStatus'
import { ChatComposer } from '../../components/ChatComposer'
import { ChatHeader } from '../../components/ChatHeader'
import { WelcomeScreen } from '../../components/WelcomeScreen'
import { CopyButton } from '../../components/CopyButton'
import { MarkdownMessage } from '../../components/MarkdownMessage'
import type { ChatMessage, Conversation } from '../../types/chat'
import type { AssistantStatusKind } from '../../components/AssistantStatus'

interface ChatWorkspaceProps {
  activeConversation: Conversation | null
  errorMessage: string | null
  isLoading: boolean
  isSending: boolean
  storageError: string | null
  canRegenerate: boolean
  messages: ChatMessage[]
  onSendMessage: (content: string) => Promise<void>
  onRetry: () => void
  onRegenerate: () => void
  onToggleSidebar: () => void
}

export function ChatWorkspace({
  activeConversation,
  errorMessage,
  isLoading,
  isSending,
  storageError,
  canRegenerate,
  messages,
  onSendMessage,
  onRetry,
  onRegenerate,
  onToggleSidebar,
}: ChatWorkspaceProps) {
  const [draft, setDraft] = useState('')
  const endOfMessagesRef = useRef<HTMLDivElement>(null)
  const hasMessages = messages.length > 0

  useEffect(() => {
    endOfMessagesRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [activeConversation?.id, messages.length, isLoading])

  const handleSendMessage = () => {
    if (!draft.trim() || isSending) return
    void onSendMessage(draft)
    setDraft('')
  }

  return (
    <main className="main-panel">
      <ChatHeader
        conversation={activeConversation}
        onToggleSidebar={onToggleSidebar}
      />
      <div className={`chat-content${hasMessages ? ' has-messages' : ''}`}>
        {!hasMessages ? (
          <WelcomeScreen onPromptSelected={setDraft} />
        ) : (
          <section aria-label="Conversation" className="message-list">
            {messages.map((message, index) =>
              message.role === 'user' ? (
                <article className="message-row user-message" key={message.id}>
                  <div className="user-avatar" aria-hidden="true">Y</div>
                  <div className="message-content">
                    <span className="message-author">You</span>
                    <p className="user-message-text">{message.content}</p>
                  </div>
                </article>
              ) : (
                <article className="message-row assistant-message" key={message.id}>
                  <div className="assistant-avatar" aria-hidden="true">✦</div>
                  <div className="message-content">
                    <span className="message-author">Sora</span>
                    <MarkdownMessage content={message.content} />
                    <div className="message-actions">
                      <CopyButton label="Copy response" text={message.content} />
                      {canRegenerate && index === messages.length - 1 && (
                        <button
                          className="message-action"
                          disabled={isSending}
                          onClick={onRegenerate}
                          type="button"
                        >
                          Regenerate
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ),
            )}
            {isLoading && <AssistantStatus status="loading" />}
            {errorMessage && (
              <AssistantStatus
                errorMessage={errorMessage}
                onRetry={onRetry}
                status={'error' satisfies AssistantStatusKind}
              />
            )}
            <div ref={endOfMessagesRef} />
          </section>
        )}
      </div>
      <div className="composer-dock">
        {isSending && !isLoading && (
          <p aria-live="polite" className="chat-notice">
            Another conversation is still receiving a response.
          </p>
        )}
        {storageError && (
          <p aria-live="polite" className="storage-notice">
            {storageError}
          </p>
        )}
        <ChatComposer
          disabled={isSending}
          onChange={setDraft}
          onSubmit={handleSendMessage}
          value={draft}
        />
      </div>
    </main>
  )
}
