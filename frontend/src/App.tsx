import { useEffect, useState } from 'react'
import { ChatWorkspace } from './features/chat/ChatWorkspace'
import { Sidebar } from './components/Sidebar'
import { useChat } from './hooks/useChat'
import { AuthScreen } from './components/AuthScreen'
import { getCurrentUser, logoutAccount } from './services/authApi'
import type { SessionUser } from './types/chat'

function App() {
  const [user, setUser] = useState<SessionUser | null>(null)
  const [isCheckingSession, setIsCheckingSession] = useState(true)
  const [sessionError, setSessionError] = useState<string | null>(null)

  const checkSession = async () => {
    setSessionError(null)
    try {
      setUser(await getCurrentUser())
    } catch (error) {
      setSessionError(
        error instanceof Error
          ? error.message
          : 'Could not verify your account session.',
      )
    } finally {
      setIsCheckingSession(false)
    }
  }

  useEffect(() => {
    let active = true
    void getCurrentUser()
      .then((currentUser) => {
        if (!active) return
        setUser(currentUser)
        setSessionError(null)
      })
      .catch((error: unknown) => {
        if (!active) return
        setSessionError(
          error instanceof Error
            ? error.message
            : 'Could not verify your account session.',
        )
      })
      .finally(() => {
        if (active) setIsCheckingSession(false)
      })

    return () => {
      active = false
    }
  }, [])

  const handleAuthenticated = (authenticatedUser: SessionUser) => {
    setUser(authenticatedUser)
    setSessionError(null)
  }

  const handleLogout = async () => {
    try {
      await logoutAccount()
      setUser(null)
      setSessionError(null)
    } catch (error) {
      setSessionError(
        error instanceof Error ? error.message : 'Sign out could not complete.',
      )
    }
  }

  if (isCheckingSession) {
    return (
      <main className="auth-screen">
        <p aria-live="polite" className="auth-loading">
          Checking your account…
        </p>
      </main>
    )
  }

  if (!user) {
    return (
      <AuthScreen
        onAuthenticated={handleAuthenticated}
        onRetrySession={() => {
          setIsCheckingSession(true)
          void checkSession()
        }}
        sessionError={sessionError}
      />
    )
  }

  return (
    <AuthenticatedWorkspace
      accountError={sessionError}
      onLogout={handleLogout}
      user={user}
    />
  )
}

interface AuthenticatedWorkspaceProps {
  accountError: string | null
  onLogout: () => void
  user: SessionUser
}

function AuthenticatedWorkspace({
  accountError,
  onLogout,
  user,
}: AuthenticatedWorkspaceProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const [newChatGeneration, setNewChatGeneration] = useState(0)
  const {
    conversations,
    activeConversation,
    messages,
    isLoading,
    errorMessage,
    startNewConversation,
    selectConversation,
    deleteConversation,
    sendMessage,
    retryLastMessage,
    regenerateLastResponse,
    canRegenerate,
    isSending,
    storageError,
    isHistoryLoading,
  } = useChat()

  const handleNewConversation = () => {
    startNewConversation()
    setNewChatGeneration((generation) => generation + 1)
    setMobileSidebarOpen(false)
  }

  if (isHistoryLoading) {
    return (
      <main className="auth-screen">
        <p aria-live="polite" className="auth-loading">
          Loading your saved conversations…
        </p>
      </main>
    )
  }

  return (
    <div
      className={`app-shell flex min-h-screen${sidebarCollapsed ? ' sidebar-collapsed' : ''}${mobileSidebarOpen ? ' mobile-sidebar-open' : ''}`}
    >
      {mobileSidebarOpen && (
        <button
          aria-label="Close navigation"
          className="sidebar-backdrop"
          onClick={() => setMobileSidebarOpen(false)}
          type="button"
        />
      )}
      <Sidebar
        activeConversationId={activeConversation?.id ?? null}
        collapsed={sidebarCollapsed}
        conversations={conversations}
        mobileOpen={mobileSidebarOpen}
        userEmail={user.email}
        onLogout={() => void onLogout()}
        onCollapse={() => setSidebarCollapsed((collapsed) => !collapsed)}
        onNewConversation={handleNewConversation}
        onDeleteConversation={(id) => {
          const conversation = conversations.find((item) => item.id === id)
          if (
            conversation &&
            window.confirm(`Delete "${conversation.title}" and its messages?`)
          ) {
            deleteConversation(id)
          }
        }}
        onSelectConversation={(id) => {
          selectConversation(id)
          setMobileSidebarOpen(false)
        }}
      />
      <ChatWorkspace
        key={activeConversation?.id ?? `new-chat-${newChatGeneration}`}
        activeConversation={activeConversation}
        errorMessage={errorMessage}
        isLoading={isLoading}
        isSending={isSending}
        storageError={accountError ?? storageError}
        canRegenerate={canRegenerate}
        messages={messages}
        onSendMessage={sendMessage}
        onRetry={retryLastMessage}
        onRegenerate={regenerateLastResponse}
        onToggleSidebar={() => {
          if (window.matchMedia('(max-width: 760px)').matches) {
            setMobileSidebarOpen((open) => !open)
          } else {
            setSidebarCollapsed((collapsed) => !collapsed)
          }
        }}
      />
    </div>
  )
}

export default App
