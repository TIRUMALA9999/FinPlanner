import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it } from 'vitest'
import ProtectedRoute from './ProtectedRoute'

function makeToken(expiresInMs) {
  const payload = { sub: 'teja@example.com', exp: Math.floor((Date.now() + expiresInMs) / 1000) }
  return `header.${btoa(JSON.stringify(payload))}.signature`
}

function renderProtected() {
  return render(
    <MemoryRouter initialEntries={['/']}>
      <Routes>
        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<p>Dashboard page</p>} />
        </Route>
        <Route path="/login" element={<p>Login page</p>} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  localStorage.clear()
})

describe('ProtectedRoute', () => {
  it('redirects to login when there is no token', () => {
    renderProtected()
    expect(screen.getByText('Login page')).toBeInTheDocument()
  })

  it('redirects to login when the token is expired', () => {
    localStorage.setItem('token', makeToken(-60 * 1000))
    renderProtected()
    expect(screen.getByText('Login page')).toBeInTheDocument()
  })

  it('renders the page with a valid token', () => {
    localStorage.setItem('token', makeToken(30 * 60 * 1000))
    renderProtected()
    expect(screen.getByText('Dashboard page')).toBeInTheDocument()
  })

  it('logs out after 20 minutes of inactivity', () => {
    localStorage.setItem('token', makeToken(30 * 60 * 1000))
    localStorage.setItem('lastActivity', String(Date.now() - 21 * 60 * 1000))
    renderProtected()
    expect(screen.getByText('Login page')).toBeInTheDocument()
    expect(localStorage.getItem('token')).toBeNull()
  })
})