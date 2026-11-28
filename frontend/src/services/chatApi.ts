import type { Message } from '@ag-ui/client'
import type { AgentConversationState, ChatMessage } from '../types/chat'

export class ChatApiError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ChatApiError'
  }
}

const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isResponseStyle(
  value: unknown,
): value is AgentConversationState['response_style'] {
  return value === 'balanced' || value === 'concise' || value === 'detailed'
}

function getAgentState(
  value: unknown,
  conversationId: string,
): AgentConversationState {
  if (
    !isRecord(value) ||
    value.conversation_id !== conversationId ||
    !Number.isInteger(value.turn_count) ||
    typeof value.turn_count !== 'number' ||
    !isResponseStyle(value.response_style)
  ) {
    throw new ChatApiError('The chat service returned invalid conversation state.')
  }

  return {
    conversation_id: conversationId,
    turn_count: value.turn_count,
    response_style: value.response_style,
  }
}

function getRequestHistory(history: ChatMessage[]): ChatMessage[] {
  const latestMessage = history.at(-1)
  if (!latestMessage || latestMessage.role !== 'user') {
    throw new ChatApiError('A user message is required to send a chat request.')
  }
  if (latestMessage.content.length > 12_000) {
    throw new ChatApiError('Messages cannot exceed 12,000 characters.')
  }

  const selected: ChatMessage[] = []
  let totalCharacters = 0
  for (const message of history.slice(-100).reverse()) {
    if (totalCharacters + message.content.length > 120_000) break
    selected.push(message)
    totalCharacters += message.content.length
  }
  return selected.reverse()
}

export async function sendChatMessage(
  conversationId: string,
  history: ChatMessage[],
  sharedState: AgentConversationState,
): Promise<{ response: string; state: AgentConversationState }> {
  const { HttpAgent } = await import('@ag-ui/client')
  const requestHistory = getRequestHistory(history)
  const agent = new HttpAgent({
    url: `${apiBaseUrl}/api/ag-ui`,
    threadId: conversationId,
    initialMessages: requestHistory.map(
      ({ id, role, content }): Message => ({ id, role, content }),
    ),
    initialState: sharedState,
    fetch: async (url, init) => {
      let response: Response
      try {
        response = await fetch(url, {
          ...init,
          credentials: 'include',
        })
      } catch {
        throw new ChatApiError(
          'Could not reach the chat service. Check that the backend is running.',
        )
      }

      if (!response.ok) {
        let body: unknown
        try {
          body = await response.clone().json()
        } catch {
          body = null
        }
        const detail =
          isRecord(body) && isRecord(body.error) ? body.error.message : undefined
        throw new ChatApiError(
          typeof detail === 'string'
            ? detail
            : 'The chat service could not complete this request.',
        )
      }
      return response
    },
  })

  let runErrorMessage: string | null = null
  return agent
    .runAgent(undefined, {
      onRunErrorEvent: ({ event }) => {
        runErrorMessage = event.message
      },
    })
    .then(({ newMessages }) => {
      if (runErrorMessage) {
        throw new ChatApiError(runErrorMessage)
      }

      const assistantMessage = [...newMessages]
        .reverse()
        .find((item) => item.role === 'assistant')
      if (
        !assistantMessage ||
        typeof assistantMessage.content !== 'string' ||
        !assistantMessage.content.trim()
      ) {
        throw new ChatApiError('The chat service returned no assistant response.')
      }
      return {
        response: assistantMessage.content,
        state: getAgentState(agent.state, conversationId),
      }
    })
    .catch((error: unknown) => {
      if (error instanceof ChatApiError) throw error
      throw new ChatApiError(
        'The chat service could not complete this request. Please try again.',
      )
    })
}
