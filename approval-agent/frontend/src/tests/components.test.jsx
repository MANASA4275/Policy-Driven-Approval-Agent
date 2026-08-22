import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import '@testing-library/jest-dom'
import StatusBadge from '../components/StatusBadge.jsx'
import ClaimsTable from '../components/ClaimsTable.jsx'

describe('StatusBadge', () => {
  it('renders the correct label for each decision status', () => {
    render(<StatusBadge status="approve" />)
    expect(screen.getByText('Approved')).toBeInTheDocument()
  })

  it('falls back to a pending state for claims not yet run', () => {
    render(<StatusBadge status="pending" />)
    expect(screen.getByText('Not yet run')).toBeInTheDocument()
  })
})

describe('ClaimsTable', () => {
  it('shows an empty state when there are no claims', () => {
    render(<ClaimsTable rows={[]} onSelect={() => {}} selectedId={null} />)
    expect(screen.getByText('No claims loaded')).toBeInTheDocument()
  })

  it('renders a row per claim with its decision status', () => {
    const rows = [
      {
        claim: { id: 1, employee: 'Priya Nair', department: 'Sales', category: 'Travel', amount: 320, receipt_attached: true },
        decision: { final_action: 'approve' },
      },
    ]
    render(<ClaimsTable rows={rows} onSelect={() => {}} selectedId={null} />)
    expect(screen.getByText('Priya Nair')).toBeInTheDocument()
    expect(screen.getByText('Approved')).toBeInTheDocument()
  })
})
