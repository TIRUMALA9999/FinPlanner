import { render, screen } from '@testing-library/react'
import React from 'react'
import { describe, expect, it } from 'vitest'

describe('test setup', () => {
  it('renders a component', () => {
    render(React.createElement('p', null, 'FinPlanner'))
    expect(screen.getByText('FinPlanner')).toBeInTheDocument()
  })
})