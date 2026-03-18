import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import AboutModal from '../AboutModal'

describe('AboutModal', () => {
  it('renders nothing when closed', () => {
    const { container } = render(<AboutModal open={false} onClose={() => {}} />)
    expect(container.firstChild).toBeNull()
  })

  it('renders content when open', () => {
    render(<AboutModal open={true} onClose={() => {}} />)
    expect(screen.getByText('How SafeRoute Works')).toBeInTheDocument()
  })

  it('shows scoring algorithm section', () => {
    render(<AboutModal open={true} onClose={() => {}} />)
    expect(screen.getByText('Scoring Algorithm')).toBeInTheDocument()
  })

  it('shows data sources', () => {
    render(<AboutModal open={true} onClose={() => {}} />)
    expect(screen.getByText('Data Sources')).toBeInTheDocument()
    expect(screen.getByText('MoRTH')).toBeInTheDocument()
    expect(screen.getByText('NCRB')).toBeInTheDocument()
  })

  it('shows severity weights', () => {
    render(<AboutModal open={true} onClose={() => {}} />)
    expect(screen.getByText('10.0x')).toBeInTheDocument()
    expect(screen.getByText('4.0x')).toBeInTheDocument()
  })

  it('calls onClose when x button clicked', () => {
    const onClose = vi.fn()
    render(<AboutModal open={true} onClose={onClose} />)
    fireEvent.click(screen.getByText('x'))
    expect(onClose).toHaveBeenCalledOnce()
  })

  it('calls onClose when backdrop clicked', () => {
    const onClose = vi.fn()
    render(<AboutModal open={true} onClose={onClose} />)
    // Click the backdrop (outer div)
    const backdrop = screen.getByText('How SafeRoute Works').closest('.fixed')
    if (backdrop) fireEvent.click(backdrop)
    expect(onClose).toHaveBeenCalled()
  })

  it('shows tech stack', () => {
    render(<AboutModal open={true} onClose={() => {}} />)
    expect(screen.getByText('FastAPI')).toBeInTheDocument()
    expect(screen.getByText('PostGIS')).toBeInTheDocument()
    expect(screen.getByText('React')).toBeInTheDocument()
  })
})
