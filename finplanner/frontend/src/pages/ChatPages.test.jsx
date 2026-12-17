import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Agents from './Agents'
import KnowledgeBase from './KnowledgeBase'
import {
  deleteDocument,
  listDocuments,
  streamChat,
} from '../services/chatService'

vi.mock('../services/chatService', () => ({
  askDocument: vi.fn(),
  sendFeedback: vi.fn(),
  streamChat: vi.fn(),
  deleteDocument: vi.fn(),
  listDocuments: vi.fn(),
  uploadDocument: vi.fn(),
}))

beforeEach(() => {
  localStorage.clear()
  vi.clearAllMocks()
})

describe('AI Chatbot page', () => {
  it('loads saved messages from localStorage', () => {
    localStorage.setItem(
      'finplanner-chat-messages',
      JSON.stringify([{ role: 'user', text: 'Old question' }]),
    )
    render(<Agents />)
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
    render(<Agents />)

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
    render(<Agents />)
    expect(screen.getByText('Old question')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))

    await waitFor(() =>
      expect(screen.queryByText('Old question')).not.toBeInTheDocument(),
    )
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