import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import SafetyScore, { scoreColor } from '../SafetyScore'

describe('SafetyScore component', () => {
  it('renders the score number', () => {
    render(<SafetyScore score={85} riskLevel="low" />)
    expect(screen.getByText('85')).toBeInTheDocument()
  })

  it('shows Low Risk for low risk level', () => {
    render(<SafetyScore score={80} riskLevel="low" />)
    expect(screen.getByText('Low Risk')).toBeInTheDocument()
  })

  it('shows Moderate Risk', () => {
    render(<SafetyScore score={60} riskLevel="moderate" />)
    expect(screen.getByText('Moderate Risk')).toBeInTheDocument()
  })

  it('shows High Risk', () => {
    render(<SafetyScore score={35} riskLevel="high" />)
    expect(screen.getByText('High Risk')).toBeInTheDocument()
  })

  it('shows Very High Risk', () => {
    render(<SafetyScore score={10} riskLevel="very_high" />)
    expect(screen.getByText('Very High Risk')).toBeInTheDocument()
  })

  it('renders large size variant', () => {
    render(<SafetyScore score={72} riskLevel="moderate" size="lg" />)
    expect(screen.getByText('Safety score out of 100')).toBeInTheDocument()
  })
})

describe('scoreColor utility', () => {
  it('returns green for high scores', () => {
    expect(scoreColor(75)).toBe('#057a55')
    expect(scoreColor(100)).toBe('#057a55')
  })

  it('returns amber for moderate scores', () => {
    expect(scoreColor(50)).toBe('#d97706')
    expect(scoreColor(74)).toBe('#d97706')
  })

  it('returns orange for high risk scores', () => {
    expect(scoreColor(25)).toBe('#ea580c')
    expect(scoreColor(49)).toBe('#ea580c')
  })

  it('returns red for very high risk scores', () => {
    expect(scoreColor(0)).toBe('#dc2626')
    expect(scoreColor(24)).toBe('#dc2626')
  })
})
