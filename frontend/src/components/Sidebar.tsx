import type { Conversation } from '../types/chat'
import { Icon } from './Icon'

interface SidebarProps {
  conversations: Conversation[]
  activeConversationId: string | null
  collapsed: boolean
  mobileOpen: boolean
  userEmail: string
  onCollapse: () => void
  onLogout: () => void
  onNewConversation: () => void
  onSelectConversation: (id: string) => void
  onDeleteConversation: (id: string) => void
}

export function Sidebar({
  conversations,
  activeConversationId,
  collapsed,
  mobileOpen,
  userEmail,
  onCollapse,
  onLogout,
  onNewConversation,
  onSelectConversation,
  onDeleteConversation,
}: SidebarProps) {
  return (
    <aside
      aria-label="Conversation navigation"
      className={`sidebar${collapsed ? ' is-collapsed' : ''}${mobileOpen ? ' is-mobile-open' : ''}`}
    >
      <div className="sidebar-top">
        <a aria-label="SoraChat AI home" className="brand" href="/">
          <span className="brand-mark">
            <Icon name="sparkles" size={19} />
          </span>
          <span className="brand-name">SoraChat<span>AI</span></span>
        </a>
        <button
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="icon-button sidebar-collapse-button"
          onClick={onCollapse}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          type="button"
        >
          <Icon name="panel" size={17} />
        </button>
      </div>

      <button
        title="New chat"
        className="new-chat-button"
        onClick={onNewConversation}
        type="button"
      >
        <Icon name="plus" size={17} />
        <span>New chat</span>
      </button>

      <div className="conversation-section">
        <div className="section-label">
          <span>Recent</span>
          {conversations.length > 0 && (
            <span className="conversation-count">{conversations.length}</span>
          )}
        </div>
        {conversations.length === 0 ? (
          <p className="sidebar-empty">Your conversations will appear here.</p>
        ) : (
          <ul className="conversation-list">
            {conversations.map((conversation) => (
              <li key={conversation.id}>
                <div className="conversation-entry">
                  <button
                    aria-current={
                      conversation.id === activeConversationId ? 'page' : undefined
                    }
                    className={`conversation-item${conversation.id === activeConversationId ? ' is-active' : ''}`}
                    onClick={() => onSelectConversation(conversation.id)}
                    title={conversation.title}
                    type="button"
                  >
                    <Icon name="message" size={16} />
                    <span>{conversation.title}</span>
                  </button>
                  <button
                    aria-label={`Delete conversation: ${conversation.title}`}
                    className="conversation-delete"
                    onClick={() => onDeleteConversation(conversation.id)}
                    title="Delete conversation"
                    type="button"
                  >
                    <Icon name="trash" size={15} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="sidebar-bottom">
        <div className="profile-card">
          <div className="profile-avatar">{userEmail.slice(0, 1).toUpperCase()}</div>
          <div className="profile-copy">
            <span className="profile-name" title={userEmail}>{userEmail}</span>
            <span className="profile-plan">Private account</span>
          </div>
          <button
            aria-label="Sign out"
            className="profile-menu sign-out-button"
            onClick={onLogout}
            title="Sign out"
            type="button"
          >
            Sign out
          </button>
        </div>
      </div>
    </aside>
  )
}
