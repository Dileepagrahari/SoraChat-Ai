import type { ChatMessage, Conversation } from '../types/chat'
import { createId, getConversationTitle } from '../utils/conversation'

export function createConversation(content: string): Conversation {
  const now = Date.now()
  const id = createId()
  const message: ChatMessage = {
    id: createId(),
    role: 'user',
    content,
    createdAt: now,
  }

  return {
    id,
    title: getConversationTitle(content),
    messages: [message],
    agentState: {
      conversation_id: id,
      turn_count: 0,
      response_style: 'balanced',
    },
    updatedAt: now,
  }
}

export function appendUserMessage(
  conversation: Conversation,
  content: string,
): Conversation {
  const now = Date.now()
  const message: ChatMessage = {
    id: createId(),
    role: 'user',
    content,
    createdAt: now,
  }

  return {
    ...conversation,
    messages: [...conversation.messages, message],
    updatedAt: now,
  }
}

export function appendAssistantMessage(
  conversation: Conversation,
  content: string,
): Conversation {
  const now = Date.now()
  const message: ChatMessage = {
    id: createId(),
    role: 'assistant',
    content,
    createdAt: now,
  }

  return {
    ...conversation,
    messages: [...conversation.messages, message],
    updatedAt: now,
  }
}

export function upsertAssistantMessage(
  conversation: Conversation,
  content: string,
): Conversation {
  const lastUserIndex = conversation.messages.findLastIndex(
    ({ role }) => role === 'user',
  )
  const assistantIndex = conversation.messages.findLastIndex(
    ({ role }, index) => role === 'assistant' && index > lastUserIndex,
  )

  if (assistantIndex === -1) return appendAssistantMessage(conversation, content)

  const now = Date.now()
  return {
    ...conversation,
    messages: conversation.messages.map((message, index) =>
      index === assistantIndex
        ? { ...message, content, createdAt: now }
        : message,
    ),
    updatedAt: now,
  }
}
