import { describe, it, expect } from 'vitest'

function fmtCurrency(value: number): string {
  return `£${value.toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

function fmtMonth(year: number, month: number): string {
  return new Date(year, month - 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })
}

describe('formatters', () => {
  describe('fmtCurrency', () => {
    it('formats whole number', () => {
      expect(fmtCurrency(1000)).toBe('£1,000.00')
    })

    it('formats with decimals', () => {
      expect(fmtCurrency(1234.5)).toBe('£1,234.50')
    })

    it('formats zero', () => {
      expect(fmtCurrency(0)).toBe('£0.00')
    })

    it('formats large number', () => {
      expect(fmtCurrency(99999.99)).toBe('£99,999.99')
    })
  })

  describe('fmtMonth', () => {
    it('formats April 2025', () => {
      expect(fmtMonth(2025, 4)).toBe('April 2025')
    })

    it('formats January', () => {
      expect(fmtMonth(2025, 1)).toBe('January 2025')
    })

    it('formats December', () => {
      expect(fmtMonth(2024, 12)).toBe('December 2024')
    })
  })
})
