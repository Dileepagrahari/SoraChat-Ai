import { useEffect, useMemo, useRef, useState } from 'react'
import type {
  AgentConversationState,
  ChatMessage,
  Conversation,
} from '../types/chat'
import {
  appendUserMessage,
  createConversation,
  upsertAssistantMessage,
} from '../services/conversationService'
import { sendChatMessage } from '../services/chatApi'
import {
  deleteConversation as deleteStoredConversation,
  listConversations,
  saveConversation,
} from '../services/conversationApi'
import { ApiError } from '../services/apiClient'

export function useChat() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const conversationsRef = useRef(conversations)
  const [storageError, setStorageError] = useState<string | null>(null)
  const [isHistoryLoading, setIsHistoryLoading] = useState(true)
  const requestInFlight = useRef(false)
  const [activeConversationId, setActiveConversationId] = useState<string | null>(
    null,
  )
  const [pendingConversationId, setPendingConversationId] = useState<
    string | null
  >(null)
  const [chatError, setChatError] = useState<{
    conversationId: string
    message: string
  } | null>(null)

  useEffect(() => {
    let active = true
    void listConversations()
      .then((loadedConversations) => {
        if (!active) return
        conversationsRef.current = loadedConversations
        setConversations(loadedConversations)
      })
      .catch((error: unknown) => {
        if (!active) return
        setStorageError(
          error instanceof Error
            ? error.message
            : 'Saved conversations could not be loaded.',
        )
      })
      .finally(() => {
        if (active) setIsHistoryLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  const activeConversation =
    conversations.find(({ id }) => id === activeConversationId) ?? null
  const messages = activeConversation?.messages ?? []
  const orderedConversations = useMemo(
    () => [...conversations].sort((a, b) => b.updatedAt - a.updatedAt),
    [conversations],
  )

  const updateConversations = (
    update: (current: Conversation[]) => Conversation[],
  ) => {
    const updated = update(conversationsRef.current)
    conversationsRef.current = updated
    setConversations(updated)
  }

  const replaceConversation = (conversation: Conversation) => {
    updateConversations((current) =>
      current.some(({ id }) => id === conversation.id)
        ? current.map((item) =>
            item.id === conversation.id ? conversation : item,
          )
        : [conversation, ...current],
    )
  }

  const startNewConversation = () => {
    setActiveConversationId(null)
    setChatError(null)
  }

  const selectConversation = (id: string) => {
    if (!conversationsRef.current.some((conversation) => conversation.id === id)) {
      return
    }
    setActiveConversationId(id)
  }

  const deleteConversation = async (id: string) => {
    try {
      await deleteStoredConversation(id)
      updateConversations((current) =>
        current.filter((conversation) => conversation.id !== id),
      )
      setActiveConversationId((current) => (current === id ? null : current))
      setChatError((current) =>
        current?.conversationId === id ? null : current,
      )
      setStorageError(null)
    } catch (error) {
      setStorageError(
        error instanceof Error
          ? error.message
          : 'Conversation could not be deleted from this account.',
      )
    }
  }

  const sendConversationMessage = async (
    conversationId: string,
    history: ChatMessage[],
    state: AgentConversationState,
  ) => {
    if (requestInFlight.current) return
    requestInFlight.current = true
    setPendingConversationId(conversationId)
    setChatError(null)

    try {
      const currentConversation = conversationsRef.current.find(
        ({ id }) => id === conversationId,
      )
      if (!currentConversation) {
        throw new Error('The conversation is no longer available.')
      }

      const persistedConversation =
        await saveConversation(currentConversation)
      replaceConversation(persistedConversation)

      const result = await sendChatMessage(conversationId, history, state)
      const latestConversation = conversationsRef.current.find(
        ({ id }) => id === conversationId,
      )
      if (!latestConversation) {
        throw new Error('The conversation is no longer available.')
      }

      const completedConversation: Conversation = {
        ...upsertAssistantMessage(latestConversation, result.response),
        agentState: result.state,
      }
      replaceConversation(
        await saveConversation(completedConversation),
      )
      setStorageError(null)
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : 'The chat service could not complete this request.'
      setChatError({ conversationId, message })
      if (error instanceof ApiError) setStorageError(message)
    } finally {
      requestInFlight.current = false
      setPendingConversationId((current) =>
        current === conversationId ? null : current,
      )
    }
  }

  const sendMessage = async (content: string) => {
    const text = content.trim()
    if (!text || requestInFlight.current) return

    let conversationId: string
    let history: ChatMessage[]
    let sharedState: AgentConversationState
    if (activeConversation) {
      const updatedConversation = appendUserMessage(activeConversation, text)
      conversationId = updatedConversation.id
      history = updatedConversation.messages
      sharedState = activeConversation.agentState
      replaceConversation(updatedConversation)
    } else {
      const conversation = createConversation(text)
      conversationId = conversation.id
      history = conversation.messages
      sharedState = conversation.agentState
      replaceConversation(conversation)
      setActiveConversationId(conversation.id)
    }

    await sendConversationMessage(conversationId, history, sharedState)
  }

  const retryLastMessage = () => {
    if (!activeConversation || requestInFlight.current) return
    const lastUserIndex = activeConversation.messages.findLastIndex(
      ({ role }) => role === 'user',
    )
    if (lastUserIndex === -1) return

    const history = activeConversation.messages.slice(0, lastUserIndex + 1)
    void sendConversationMessage(activeConversation.id, history, {
      ...activeConversation.agentState,
      turn_count: history.filter(({ role }) => role === 'assistant').length,
    })
  }

  const regenerateLastResponse = () => {
    if (!activeConversation || requestInFlight.current) return
    const lastUserIndex = activeConversation.messages.findLastIndex(
      ({ role }) => role === 'user',
    )
    const lastAssistantIndex = activeConversation.messages.findLastIndex(
      ({ role }) => role === 'assistant',
    )
    if (
      lastUserIndex === -1 ||
      lastAssistantIndex !== activeConversation.messages.length - 1
    ) {
      return
    }

    const history = activeConversation.messages.slice(0, lastUserIndex + 1)
    void sendConversationMessage(activeConversation.id, history, {
      ...activeConversation.agentState,
      turn_count: history.filter(({ role }) => role === 'assistant').length,
    })
  }

  return {
    conversations: orderedConversations,
    activeConversation,
    messages,
    isLoading:
      activeConversationId !== null &&
      pendingConversationId === activeConversationId,
    isSending: pendingConversationId !== null,
    isHistoryLoading,
    storageError,
    canRegenerate:
      messages.length > 0 &&
      messages[messages.length - 1]?.role === 'assistant',
    errorMessage:
      activeConversationId !== null &&
      chatError?.conversationId === activeConversationId
        ? chatError.message
        : null,
    startNewConversation,
    selectConversation,
    deleteConversation,
    sendMessage,
    retryLastMessage,
    regenerateLastResponse,
  }
}
