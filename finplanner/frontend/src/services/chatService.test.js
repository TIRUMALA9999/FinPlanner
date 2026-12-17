import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  askDocument,
  deleteDocument,
  sendChat,
  sendFeedback,
  uploadDocument,
} from './chatService'
import { getDashboardData } from './dashboardService'

beforeEach(() => {
  localStorage.clear()
  localStorage.setItem('token', 'abc')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

function streamResponse(text) {
  const encoded = new TextEncoder().encode(text)
  let sent = false
  return {
    ok: true,
    body: {
      getReader: () => ({
        read: async () => {
          if (sent) return { done: true }
          sent = true
          return { done: false, value: encoded }
        },
      }),
    },
  }
}

describe('chatService remaining functions', () => {
  it('sendChat posts the prompt and returns the answer', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ response: 'Hello' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await sendChat('hi')

    expect(result).toEqual({ response: 'Hello' })
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/chat'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ prompt: 'hi' }),
      }),
    )
  })

  it('uploadDocument sends the file as form data', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ filename: 'policy.pdf', chunks_indexed: 12 }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const file = new File(['hello'], 'policy.pdf')
    const result = await uploadDocument(file)

    expect(result.chunks_indexed).toBe(12)
    const body = fetchMock.mock.calls[0][1].body
    expect(body.get('file')).toBe(file)
  })

  it('askDocument streams the answer for an attached file', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        streamResponse(JSON.stringify({ response: 'Answer' }) + '\n'),
      ),
    )

    const chunks = []
    await askDocument(new File(['x'], 'a.pdf'), 'what?', (d) =>
      chunks.push(d),
    )

    expect(chunks).toEqual([{ response: 'Answer' }])
  })

  it('sendFeedback posts trace id and rating', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ saved: true }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await sendFeedback('trace-1', 'up', 'q', 'a')

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/chat/feedback'),
      expect.objectContaining({
        body: JSON.stringify({
          trace_id: 'trace-1',
          rating: 'up',
          question: 'q',
          answer: 'a',
        }),
      }),
    )
  })

  it('deleteDocument encodes the filename in the URL', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({}),
    })
    vi.stubGlobal('fetch', fetchMock)

    await deleteDocument('my policy.pdf')

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/chat/document/my%20policy.pdf'),
      expect.objectContaining({ method: 'DELETE' }),
    )
  })

  it('shows the backend detail message on error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 400,
        json: async () => ({ detail: 'File too large' }),
      }),
    )

    await expect(uploadDocument(new File(['x'], 'a.pdf'))).rejects.toThrow(
      'File too large',
    )
  })
})

describe('dashboardService', () => {
  it('maps backend fields to dashboard data', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          heading: 'Welcome',
          accounts: [],
          totalBalance: 5000,
          upcomingTransactions: [],
          inflowIncome: [],
          quickAccess: [],
        }),
      }),
    )

    const result = await getDashboardData()

    expect(result.dashboardHeading).toBe('Welcome')
    expect(result.totalBalance).toBe(5000)
  })

  it('throws when the dashboard fails to load', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))
    await expect(getDashboardData()).rejects.toThrow(
      'Failed to load dashboard',
    )
  })
})