import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Transactions from './Transactions'
import {
  createTransaction,
  deleteTransaction,
  getTransactions,
} from '../services/transactionService'

const refreshDashboard = vi.fn()

vi.mock('../services/transactionService', () => ({
  getTransactions: vi.fn(),
  createTransaction: vi.fn(),
  deleteTransaction: vi.fn(),
}))

vi.mock('../context/DashboardContext', () => ({
  useDashboard: () => ({ refreshDashboard }),
}))

const rows = [
  { id: 1, date: '16/12/26', name: 'Acme', tag: 'Supplier', amount: -90 },
  { id: 2, date: '15/12/26', name: 'Globex', tag: 'Stocks', amount: 250 },
]

beforeEach(() => {
  vi.clearAllMocks()
  getTransactions.mockResolvedValue(rows)
})

describe('Transactions page', () => {
  it('renders transactions from the service', async () => {
    render(<Transactions />)
    expect(await screen.findByText('Acme')).toBeInTheDocument()
    expect(screen.getByText('Globex')).toBeInTheDocument()
    expect(screen.getByText(/2 transactions/)).toBeInTheDocument()
  })

  it('filters rows by search text', async () => {
    render(<Transactions />)
    await screen.findByText('Acme')

    fireEvent.change(
      screen.getByPlaceholderText(/Search date, company, tag/),
      { target: { value: 'globex' } },
    )

    expect(screen.queryByText('Acme')).not.toBeInTheDocument()
    expect(screen.getByText('Globex')).toBeInTheDocument()
  })

  it('deletes a row after confirmation and refreshes dashboard', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    deleteTransaction.mockResolvedValue({})
    getTransactions
      .mockResolvedValueOnce(rows)
      .mockResolvedValueOnce([rows[1]])

    render(<Transactions />)
    await screen.findByText('Acme')

    fireEvent.click(screen.getByLabelText('Delete Acme'))

    await waitFor(() =>
      expect(screen.queryByText('Acme')).not.toBeInTheDocument(),
    )
    expect(deleteTransaction).toHaveBeenCalledWith(1)
    expect(refreshDashboard).toHaveBeenCalled()
  })

  it('adds a transaction through the modal', async () => {
    createTransaction.mockResolvedValue({})
    render(<Transactions />)
    await screen.findByText('Acme')

    fireEvent.click(screen.getByRole('button', { name: /Add Transaction/ }))
    fireEvent.change(screen.getByPlaceholderText('e.g. 250 or -90'), {
      target: { value: '100' },
    })
    fireEvent.change(screen.getByPlaceholderText('Company Name'), {
      target: { value: 'Initech' },
    })
    fireEvent.change(
      screen.getByPlaceholderText('e.g. Stocks, Supplier, Subscription'),
      { target: { value: 'Supplier' } },
    )
    fireEvent.click(
      screen.getAllByRole('button', { name: 'Add Transaction' })[1],
    )

    await waitFor(() =>
      expect(createTransaction).toHaveBeenCalledWith(
        expect.objectContaining({
          amount: 100,
          name: 'Initech',
          tag: 'Supplier',
          accountId: 1,
        }),
      ),
    )
    expect(refreshDashboard).toHaveBeenCalled()
  })
})