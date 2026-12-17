import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Dashboard from './Dashboard'
import MainLayout from '../layouts/MainLayout'
import { getDashboardData } from '../services/dashboardService'

let dashboardValue

vi.mock('../context/DashboardContext', () => ({
  default: { Provider: ({ children }) => children },
  useDashboard: () => dashboardValue,
}))

vi.mock('../services/dashboardService', () => ({
  getDashboardData: vi.fn(),
}))

const data = {
  accounts: [{ id: 1, name: 'Main Account', balance: 5000 }],
  upcomingTransactions: [
    { id: 1, date: '16/12/26', name: 'Acme', tag: 'Supplier', amount: -90 },
  ],
  inflowIncome: [{ label: 'Dec', income: 3000, expenses: 1200 }],
  quickAccess: ['Reports'],
}

beforeEach(() => {
  vi.clearAllMocks()
  dashboardValue = { data: null, totalBalance: 0, error: '' }
})

describe('Dashboard page', () => {
  it('shows loading before data arrives', () => {
    render(<Dashboard />)
    expect(screen.queryByText('My accounts')).not.toBeInTheDocument()
  })

  it('shows the error when loading fails', () => {
    dashboardValue = { data: null, totalBalance: 0, error: 'Backend down' }
    render(<Dashboard />)
    expect(screen.getByText(/Backend down/)).toBeInTheDocument()
  })

  it('renders accounts, total, transactions and chart', () => {
    dashboardValue = { data, totalBalance: 5000, error: '' }
    render(<Dashboard />)

    expect(screen.getByText('My accounts')).toBeInTheDocument()
    expect(screen.getByText('Main Account')).toBeInTheDocument()
    expect(screen.getAllByText('€5.000').length).toBeGreaterThan(0)
    expect(screen.getByText('Acme')).toBeInTheDocument()
    expect(screen.getByText('Inflow & Income')).toBeInTheDocument()
    expect(screen.getByText('Dec')).toBeInTheDocument()
    expect(screen.getByText('Quick Access')).toBeInTheDocument()
  })
})

describe('MainLayout', () => {
  it('loads dashboard data and toggles the sidebar', async () => {
    dashboardValue = { data, totalBalance: 5000, error: '' }
    getDashboardData.mockResolvedValue({ ...data, totalBalance: 5000 })

    render(
      <MemoryRouter>
        <Routes>
          <Route element={<MainLayout />}>
            <Route index element={<p>Home page</p>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Home page')).toBeInTheDocument()
    expect(getDashboardData).toHaveBeenCalled()
    expect(screen.getByText('Logout')).toBeInTheDocument()

    fireEvent.click(screen.getByLabelText('Toggle sidebar'))
    expect(screen.queryByText('Logout')).not.toBeInTheDocument()
  })

  it('logout clears the token', async () => {
    dashboardValue = { data, totalBalance: 5000, error: '' }
    getDashboardData.mockResolvedValue({ ...data, totalBalance: 5000 })
    localStorage.setItem('token', 'abc')

    render(
      <MemoryRouter>
        <Routes>
          <Route element={<MainLayout />}>
            <Route index element={<p>Home page</p>} />
          </Route>
          <Route path="/login" element={<p>Login page</p>} />
        </Routes>
      </MemoryRouter>,
    )

    fireEvent.click(await screen.findByText('Logout'))
    expect(await screen.findByText('Login page')).toBeInTheDocument()
    expect(localStorage.getItem('token')).toBeNull()
  })
})