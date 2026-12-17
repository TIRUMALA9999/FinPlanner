import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  getAuthHeaders,
  login,
  logout,
  msUntilExpiry,
  refreshToken,
  register,
} from './authService'

beforeEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('login', () => {
  it('posts credentials and returns the token', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ access_token: 'abc', token_type: 'bearer' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await login('teja@example.com', 'secret')

    expect(result.access_token).toBe('abc')
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/auth/login'),
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('throws on invalid credentials', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))
    await expect(login('teja@example.com', 'wrong')).rejects.toThrow(
      'Invalid email or password',
    )
  })
})

describe('register', () => {
  it('throws the backend detail on duplicate email', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        json: async () => ({ detail: 'Email already registered' }),
      }),
    )
    await expect(register('teja@example.com', 'secret')).rejects.toThrow(
      'Email already registered',
    )
  })
})

describe('refreshToken', () => {
  it('saves the new token and returns true', async () => {
    localStorage.setItem('token', 'old.header.signature')
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ access_token: 'new.header.signature' }),
      }),
    )

    const ok = await refreshToken()

    expect(ok).toBe(true)
    expect(localStorage.getItem('token')).toBe('new.header.signature')
  })

  it('returns false when the session is invalid', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))
    expect(await refreshToken()).toBe(false)
  })
})

describe('token helpers', () => {
  it('getAuthHeaders returns Bearer header when token exists', () => {
    localStorage.setItem('token', 'abc')
    expect(getAuthHeaders()).toEqual({ Authorization: 'Bearer abc' })
  })

  it('getAuthHeaders returns empty object without token', () => {
    expect(getAuthHeaders()).toEqual({})
  })

  it('logout clears token and lastActivity', () => {
    localStorage.setItem('token', 'abc')
    localStorage.setItem('lastActivity', '123')
    logout()
    expect(localStorage.getItem('token')).toBeNull()
    expect(localStorage.getItem('lastActivity')).toBeNull()
  })

  it('msUntilExpiry returns 0 without a token', () => {
    expect(msUntilExpiry()).toBe(0)
  })
})