import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Chatbot from './Chatbot'
import Agent from './Agent'
import KnowledgeBase from './KnowledgeBase'
import {
  deleteDocument,
  listDocuments,
  streamChat,
} from '../services/chatService'
import {
  askAgent,
  confirmAgentTransaction,
  getAgentMediaObjectUrl,
  getAgentPlan,
  sendAgentFeedback,
  streamAgent,
  undoAgentTransaction,
} from '../services/agentService'

const { refreshDashboard } = vi.hoisted(() => ({
  refreshDashboard: vi.fn(),
}))

vi.mock('../context/DashboardContext', () => ({
  useDashboard: () => ({ refreshDashboard }),
}))

vi.mock('../services/chatService', () => ({
  askDocument: vi.fn(),
  sendFeedback: vi.fn(),
  streamChat: vi.fn(),
  deleteDocument: vi.fn(),
  listDocuments: vi.fn(),
  uploadDocument: vi.fn(),
}))

vi.mock('../services/agentService', () => ({
  askAgent: vi.fn(),
  confirmAgentTransaction: vi.fn(),
  getAgentMediaObjectUrl: vi.fn(),
  getAgentPlan: vi.fn(),
  sendAgentFeedback: vi.fn(),
  streamAgent: vi.fn(),
  undoAgentTransaction: vi.fn(),
}))

beforeEach(() => {
  localStorage.clear()
  vi.clearAllMocks()
  refreshDashboard.mockResolvedValue(undefined)
  getAgentPlan.mockResolvedValue({
    requires_preview: false,
    risk_level: 'low',
    steps: [],
    reason: 'Simple read-only request.',
  })
  sendAgentFeedback.mockResolvedValue({
    saved: true,
    message: 'Thanks for your feedback.',
  })
  streamAgent.mockImplementation(async (prompt, signal, onEvent) => {
    const result = await askAgent(prompt, signal)
    onEvent({ type: 'status', message: 'Checking your information...' })
    onEvent({ type: 'token', text: result.response })
    onEvent({ type: 'done', result })
    return result
  })
})

describe('AI Chatbot page', () => {
  it('loads saved messages from localStorage', () => {
    localStorage.setItem(
      'finplanner-chat-messages',
      JSON.stringify([{ role: 'user', text: 'Old question' }]),
    )
    render(<Chatbot />)
    expect(screen.getByText('Old question')).toBeInTheDocument()
  })

  it('streams an answer with sources', async () => {
    streamChat.mockImplementation(async (question, onChunk, onSources) => {
      onSources(
        [{ filename: 'policy.pdf', chunk_index: 3, score: 0.912 }],
        'trace-1',
      )
      onChunk({ response: 'Meals above 5000 need approval.' })
    })
    render(<Chatbot />)

    fireEvent.change(screen.getByPlaceholderText('Ask anything...'), {
      target: { value: 'What is the meal limit?' },
    })
    fireEvent.keyDown(screen.getByPlaceholderText('Ask anything...'), {
      key: 'Enter',
    })

    expect(
      await screen.findByText('Meals above 5000 need approval.'),
    ).toBeInTheDocument()
    expect(screen.getByText(/policy\.pdf#3/)).toBeInTheDocument()
  })

  it('clear removes messages and storage', async () => {
    localStorage.setItem(
      'finplanner-chat-messages',
      JSON.stringify([{ role: 'user', text: 'Old question' }]),
    )
    render(<Chatbot />)
    expect(screen.getByText('Old question')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))

    await waitFor(() =>
      expect(screen.queryByText('Old question')).not.toBeInTheDocument(),
    )
  })
})

describe('AI Agent page', () => {
  it('attaches a file and sends it with the question', async () => {
    askAgent.mockResolvedValue({
      response: 'The attachment limit is 5000.',
      tools_used: [],
      artifacts: [],
      steps: 1,
      stopped_reason: 'final_answer',
    })
    const { container } = render(<Agent />)
    const file = new File(['Meal limit is 5000.'], 'policy.txt', {
      type: 'text/plain',
    })

    fireEvent.change(container.querySelector('input[type="file"]'), {
      target: { files: [file] },
    })
    expect(screen.getByText(/policy\.txt/)).toBeInTheDocument()

    fireEvent.change(
      screen.getByPlaceholderText('Ask about this attachment...'),
      { target: { value: 'What is the limit?' } },
    )
    fireEvent.click(screen.getByRole('button', { name: 'Send message' }))

    expect(
      await screen.findByText('The attachment limit is 5000.'),
    ).toBeInTheDocument()
    expect(streamAgent).toHaveBeenCalledWith(
      'What is the limit?',
      expect.anything(),
      expect.any(Function),
      file,
    )
  })

  it('shows which tool was checked', async () => {
    askAgent.mockResolvedValue({
      response: 'Your total balance is 1000.',
      tools_used: ['get_balance'],
      artifacts: [],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { target: { value: 'What is my balance?' } },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(
      await screen.findByText('Your total balance is 1000.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Checked:')).toBeInTheDocument()
    expect(screen.getByText('get_balance')).toBeInTheDocument()
  })

  it('saves thumbs up feedback under an answer', async () => {
    askAgent.mockResolvedValue({
      response: 'Your total balance is 1000.',
      tools_used: ['get_balance'],
      artifacts: [],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { target: { value: 'What is my balance?' } },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    await screen.findByText('Your total balance is 1000.')
    fireEvent.click(
      screen.getByRole('button', { name: 'Good answer' }),
    )

    expect(
      await screen.findByText('Thanks for your feedback.'),
    ).toBeInTheDocument()
    expect(sendAgentFeedback).toHaveBeenCalledWith({
      prompt: 'What is my balance?',
      response: 'Your total balance is 1000.',
      tools_used: ['get_balance'],
      rating: 'up',
      reason: null,
    })
  })

  it('saves thumbs down feedback with a reason', async () => {
    askAgent.mockResolvedValue({
      response: 'Your total balance is 1000.',
      tools_used: ['get_balance'],
      artifacts: [],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { target: { value: 'What is my balance?' } },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    await screen.findByText('Your total balance is 1000.')
    fireEvent.click(
      screen.getByRole('button', { name: 'Bad answer' }),
    )
    fireEvent.click(
      screen.getByRole('button', { name: 'Wrong number' }),
    )

    expect(
      await screen.findByText('Thanks for your feedback.'),
    ).toBeInTheDocument()
    expect(sendAgentFeedback).toHaveBeenCalledWith({
      prompt: 'What is my balance?',
      response: 'Your total balance is 1000.',
      tools_used: ['get_balance'],
      rating: 'down',
      reason: 'wrong_number',
    })
  })

  it('shows plan preview before a complex request', async () => {
    getAgentPlan.mockResolvedValue({
      requires_preview: true,
      risk_level: 'medium',
      steps: [
        'Analyze matching transactions and calculate totals.',
        'Check your account balances.',
        'Return the final result.',
      ],
      reason: 'This request needs more than one check.',
    })
    askAgent.mockResolvedValue({
      response: 'Stocks total is 2656 and balance is 168900.',
      tools_used: ['analyze_transactions', 'get_balance'],
      artifacts: [],
      steps: 3,
      stopped_reason: 'final_answer',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      {
        target: {
          value:
            'How much did I receive from stocks and what is my balance?',
        },
      },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(await screen.findByText('Plan preview')).toBeInTheDocument()
    expect(
      screen.getByText('Medium risk: please review before running.'),
    ).toBeInTheDocument()
    expect(streamAgent).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Proceed' }))

    expect(
      await screen.findByText(
        'Stocks total is 2656 and balance is 168900.',
      ),
    ).toBeInTheDocument()
    expect(streamAgent).toHaveBeenCalledTimes(1)
  })

  it('shows high risk confirmation for a write request', async () => {
    getAgentPlan.mockResolvedValue({
      requires_preview: true,
      risk_level: 'high',
      steps: [
        'Show the exact change for your confirmation before saving.',
        'Return the final result.',
      ],
      reason: 'This request may change your data.',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { target: { value: 'Delete my latest transaction.' } },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(
      await screen.findByText(
        'High risk: this may change your data.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Confirm' }),
    ).toBeInTheDocument()
    expect(streamAgent).not.toHaveBeenCalled()
  })

  it('cancels plan preview without running agent', async () => {
    getAgentPlan.mockResolvedValue({
      requires_preview: true,
      risk_level: 'medium',
      steps: ['Generate the requested image.', 'Return the final result.'],
      reason: 'This request will generate media.',
    })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { target: { value: 'Generate an image of a piggy bank.' } },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(await screen.findByText('Plan preview')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(
      await screen.findByText('Plan cancelled. Nothing was run.'),
    ).toBeInTheDocument()
    expect(streamAgent).not.toHaveBeenCalled()
  })

  it('renders generated audio artifact', async () => {
    askAgent.mockResolvedValue({
      response: 'Your audio is ready.',
      tools_used: ['generate_audio'],
      artifacts: [
        {
          type: 'audio',
          media_id: 'abc123',
          url: '/api/agent/media/abc123',
          mime_type: 'audio/wav',
          text: 'Welcome to FinPlanner.',
        },
      ],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    getAgentMediaObjectUrl.mockResolvedValue('blob:audio-url')

    const { container } = render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      {
        target: {
          value: 'Generate audio saying Welcome to FinPlanner.',
        },
      },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(
      await screen.findByText('Welcome to FinPlanner.'),
    ).toBeInTheDocument()
    expect(getAgentMediaObjectUrl).toHaveBeenCalledWith(
      '/api/agent/media/abc123',
    )

    await waitFor(() => {
      expect(container.querySelector('audio')).toHaveAttribute(
        'src',
        'blob:audio-url',
      )
    })
  })

  it('renders generated image artifact', async () => {
    askAgent.mockResolvedValue({
      response: 'Your image is ready.',
      tools_used: ['generate_image'],
      artifacts: [
        {
          type: 'image',
          media_id: 'def456',
          url: '/api/agent/media/def456',
          mime_type: 'image/png',
          text: 'A green piggy bank on a white desk.',
        },
      ],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    getAgentMediaObjectUrl.mockResolvedValue('blob:image-url')

    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      {
        target: {
          value: 'Generate an image of a green piggy bank.',
        },
      },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(
      await screen.findByText(
        'A green piggy bank on a white desk.',
      ),
    ).toBeInTheDocument()
    expect(getAgentMediaObjectUrl).toHaveBeenCalledWith(
      '/api/agent/media/def456',
    )

    const image = await screen.findByRole('img', {
      name: 'A green piggy bank on a white desk.',
    })
    expect(image).toHaveAttribute('src', 'blob:image-url')
    expect(screen.getByText('generate_image')).toBeInTheDocument()
  })

  it('confirms and undoes a transaction proposal', async () => {
    askAgent.mockResolvedValue({
      response: 'The proposal is ready for confirmation.',
      tools_used: ['prepare_transaction'],
      artifacts: [
        {
          type: 'transaction_proposal',
          proposal_id: 'proposal-1',
          idempotency_key: 'proposal-1',
          date: '21/12/26',
          date_display: 'December 21, 2026',
          amount: -500,
          name: 'Groceries',
          tag: 'Food',
          account_id: 4,
          account_name: 'Savings',
        },
      ],
      steps: 2,
      stopped_reason: 'final_answer',
    })
    confirmAgentTransaction.mockResolvedValue({
      id: 99,
      duplicate: false,
    })
    undoAgentTransaction.mockResolvedValue({ deleted: true })
    render(<Agent />)

    fireEvent.change(
      screen.getByPlaceholderText('Ask the finance agent...'),
      {
        target: {
          value:
            'Add transaction Groceries 500 expense, tag Food, account Savings.',
        },
      },
    )
    fireEvent.keyDown(
      screen.getByPlaceholderText('Ask the finance agent...'),
      { key: 'Enter' },
    )

    expect(
      await screen.findByText('Confirm transaction'),
    ).toBeInTheDocument()
    expect(screen.getByText('Expense 500')).toBeInTheDocument()
    expect(screen.getByText('Savings')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    expect(
      await screen.findByText('Transaction saved.'),
    ).toBeInTheDocument()
    expect(confirmAgentTransaction).toHaveBeenCalledTimes(1)
    expect(refreshDashboard).toHaveBeenCalledTimes(1)

    fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
    expect(
      await screen.findByText('Transaction removed.'),
    ).toBeInTheDocument()
    expect(undoAgentTransaction).toHaveBeenCalledWith(99)
    expect(refreshDashboard).toHaveBeenCalledTimes(2)
  })
})

describe('Knowledge Base page', () => {
  it('lists documents with chunk counts', async () => {
    listDocuments.mockResolvedValue({
      documents: [
        { filename: 'policy.pdf', chunks: 12, uploaded_by: 'teja' },
        { filename: 'hr.pdf', chunks: 8, uploaded_by: 'teja' },
      ],
    })
    render(<KnowledgeBase />)

    expect(await screen.findByText('policy.pdf')).toBeInTheDocument()
    expect(screen.getByText('hr.pdf')).toBeInTheDocument()
    expect(screen.getByText('20')).toBeInTheDocument()
  })

  it('deletes a document after confirmation', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    deleteDocument.mockResolvedValue({})
    listDocuments
      .mockResolvedValueOnce({
        documents: [{ filename: 'policy.pdf', chunks: 12, uploaded_by: 'teja' }],
      })
      .mockResolvedValueOnce({ documents: [] })

    render(<KnowledgeBase />)
    await screen.findByText('policy.pdf')

    const deleteButtons = screen.getAllByRole('button')
    const deleteButton = deleteButtons[deleteButtons.length - 1]
    fireEvent.click(deleteButton)

    await waitFor(() =>
      expect(deleteDocument).toHaveBeenCalledWith('policy.pdf'),
    )
  })
})