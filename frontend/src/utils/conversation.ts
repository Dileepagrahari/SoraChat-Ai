export function createId(): string {
  return globalThis.crypto.randomUUID()
}

export function getConversationTitle(message: string): string {
  const normalized = message.replace(/\s+/g, ' ').trim()
  return normalized.length > 42
    ? `${normalized.slice(0, 42).trimEnd()}…`
    : normalized
}
