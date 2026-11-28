import type { Conversation } from '../types/chat'
import { apiRequest } from './apiClient'

export function listConversations(): Promise<Conversation[]> {
  return apiRequest<Conversation[]>('/api/conversations')
}

export function saveConversation(
  conversation: Conversation,
): Promise<Conversation> {
  return apiRequest<Conversation>(
    `/api/conversations/${encodeURIComponent(conversation.id)}`,
    {
      method: 'PUT',
      body: JSON.stringify({
        title: conversation.title,
        messages: conversation.messages,
        agentState: conversation.agentState,
      }),
    },
  )
}

export function deleteConversation(conversationId: string): Promise<void> {
  return apiRequest<void>(
    `/api/conversations/${encodeURIComponent(conversationId)}`,
    { method: 'DELETE' },
  )
}
