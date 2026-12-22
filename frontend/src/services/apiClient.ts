import { messageForError } from '@/composables/errorMessages'
import type { ApiErrorBody } from '@/types/portfolio'

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === 'object' && value !== null && 'error' in value
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', messageForError('NETWORK_ERROR', ''))
  }
  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const code = isErrorBody(payload) ? payload.error.code : `HTTP_${response.status}`
    const detail = isErrorBody(payload) ? payload.error.message : ''
    throw new ApiError(response.status, code, messageForError(code, detail))
  }
  return payload as T
}
