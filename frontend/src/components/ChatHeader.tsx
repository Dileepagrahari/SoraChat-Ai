import type { Conversation } from '../types/chat'
import { Icon } from './Icon'

interface ChatHeaderProps {
  conversation: Conversation | null
  onToggleSidebar: () => void
}

export function ChatHeader({
  conversation,
  onToggleSidebar,
}: ChatHeaderProps) {
  return (
    <header className="chat-header">
      <div className="header-leading">
        <button
          aria-label="Toggle conversation navigation"
          className="icon-button header-menu-button"
          onClick={onToggleSidebar}
          type="button"
        >
          <Icon name="menu" size={19} />
        </button>
        <div className="breadcrumb">
          <span className="breadcrumb-root">SoraChat</span>
          <span className="breadcrumb-divider">/</span>
          <span className="breadcrumb-current">
            {conversation?.title ?? 'New chat'}
          </span>
        </div>
      </div>
      <div className="header-actions">
        <span className="model-indicator">
          <span className="status-dot" />
          <span>Workspace</span>
        </span>
      </div>
    </header>
  )
}
