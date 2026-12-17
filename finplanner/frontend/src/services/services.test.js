import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createTransaction,
  deleteTransaction,
  getTransactions,
} from './transactionService'
import { listDocuments, streamChat } from './chatService'
import { formatCurrency } from '../utils/formatCurrency'

beforeEach(() => {
  localStorage.clear()
  localStorage.setItem('token', 'abc')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('transactionService', () => {
  it('getTransactions sends page, limit and auth header', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ id: 1 }],
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await getTransactions(1, 100)

    expect(result).toEqual([{ id: 1 }])
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/transactions?page=1&limit=100'),
      expect.objectContaining({
        headers: { Authorization: 'Bearer abc' },
      }),
    )
  })

  it('createTransaction posts JSON with auth header', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: 5 }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await createTransaction({ name: 'Acme', amount: 100 })

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/transactions'),
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('deleteTransaction uses DELETE on the id URL', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({}),
    })
    vi.stubGlobal('fetch', fetchMock)

    await deleteTransaction(7)

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/transactions/7'),
      expect.objectContaining({ method: 'DELETE' }),
    )
  })

  it('throws when the backend fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))
    await expect(getTransactions()).rejects.toThrow(
      'Failed to fetch transactions',
    )
  })
})

describe('chatService', () => {
  it('streamChat parses sources line and answer lines', async () => {
    const lines = [
      JSON.stringify({
        sources: [{ filename: 'policy.pdf', chunk_index: 3 }],
        trace_id: 'trace-1',
      }),
      JSON.stringify({ response: 'Hello' }),
      '',
    ].join('\n')
    const encoded = new TextEncoder().encode(lines)
    let sent = false
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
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
      }),
    )

    const chunks = []
    let sources = null
    await streamChat(
      'hi',
      (data) => chunks.push(data),
      (s) => {
        sources = s
      },
    )

    expect(sources).toEqual([{ filename: 'policy.pdf', chunk_index: 3 }])
    expect(chunks).toEqual([{ response: 'Hello' }])
  })

  it('listDocuments throws session message on 401', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 401 }),
    )
    await expect(listDocuments()).rejects.toThrow(
      'Session expired. Please login again.',
    )
  })
})

describe('formatCurrency', () => {
  it('formats positive and negative amounts', () => {
    expect(formatCurrency(250)).toBe('€250')
    expect(formatCurrency(-90)).toBe('-€90')
    expect(formatCurrency(0)).toBe('€0')
  })
})