export type MessageRole = 'user' | 'assistant'

export interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  createdAt: number
}

export interface AgentConversationState {
  conversation_id: string
  turn_count: number
  response_style: 'balanced' | 'concise' | 'detailed'
}

export interface Conversation {
  id: string
  title: string
  messages: ChatMessage[]
  agentState: AgentConversationState
  updatedAt: number
}

export interface SessionUser {
  email: string
}
