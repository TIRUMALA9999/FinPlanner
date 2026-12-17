import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Login from './Login'
import Register from './Register'
import { login, register } from '../services/authService'

vi.mock('../services/authService', () => ({
  login: vi.fn(),
  register: vi.fn(),
  saveToken: vi.fn((token) => localStorage.setItem('token', token)),
}))

function renderPage(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/" element={<p>Home page</p>} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  localStorage.clear()
  vi.clearAllMocks()
})

describe('Login page', () => {
  it('saves the token and goes home on success', async () => {
    login.mockResolvedValue({ access_token: 'abc' })
    renderPage('/login')

    fireEvent.change(screen.getByPlaceholderText('Email'), {
      target: { value: 'teja@example.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('Password'), {
      target: { value: 'secret' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Login' }))

    expect(await screen.findByText('Home page')).toBeInTheDocument()
    expect(localStorage.getItem('token')).toBe('abc')
  })

  it('shows an error on wrong password', async () => {
    login.mockRejectedValue(new Error('Invalid email or password'))
    renderPage('/login')

    fireEvent.change(screen.getByPlaceholderText('Email'), {
      target: { value: 'teja@example.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('Password'), {
      target: { value: 'wrong' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Login' }))

    expect(
      await screen.findByText('Invalid email or password'),
    ).toBeInTheDocument()
  })
})

describe('Register page', () => {
  it('shows error when passwords do not match', async () => {
    renderPage('/register')

    fireEvent.change(screen.getByPlaceholderText('Email'), {
      target: { value: 'teja@example.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('Password'), {
      target: { value: 'secret1' },
    })
    fireEvent.change(screen.getByPlaceholderText('Confirm password'), {
      target: { value: 'secret2' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Register' }))

    expect(
      await screen.findByText('Passwords do not match'),
    ).toBeInTheDocument()
    expect(register).not.toHaveBeenCalled()
  })

  it('shows success message after creating the user', async () => {
    register.mockResolvedValue({ id: 1, email: 'teja@example.com' })
    renderPage('/register')

    fireEvent.change(screen.getByPlaceholderText('Email'), {
      target: { value: 'teja@example.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('Password'), {
      target: { value: 'secret' },
    })
    fireEvent.change(screen.getByPlaceholderText('Confirm password'), {
      target: { value: 'secret' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Register' }))

    expect(
      await screen.findByText(/User created successfully/),
    ).toBeInTheDocument()
  })

  it('shows backend error on duplicate email', async () => {
    register.mockRejectedValue(new Error('Email already registered'))
    renderPage('/register')

    fireEvent.change(screen.getByPlaceholderText('Email'), {
      target: { value: 'teja@example.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('Password'), {
      target: { value: 'secret' },
    })
    fireEvent.change(screen.getByPlaceholderText('Confirm password'), {
      target: { value: 'secret' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Register' }))

    expect(
      await screen.findByText('Email already registered'),
    ).toBeInTheDocument()
  })
})