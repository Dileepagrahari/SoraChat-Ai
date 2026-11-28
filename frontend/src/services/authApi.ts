import { ApiError, apiRequest } from './apiClient'
import type { SessionUser } from '../types/chat'

export async function getCurrentUser(): Promise<SessionUser | null> {
  try {
    return await apiRequest<SessionUser>('/api/auth/me')
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  }
}

export function registerAccount(
  email: string,
  password: string,
): Promise<SessionUser> {
  return apiRequest<SessionUser>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function loginAccount(
  email: string,
  password: string,
): Promise<SessionUser> {
  return apiRequest<SessionUser>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function logoutAccount(): Promise<void> {
  return apiRequest<void>('/api/auth/logout', { method: 'POST' })
}
