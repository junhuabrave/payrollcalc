/**
 * Frontend calculation helper tests.
 * These replicate the boundary cases from the backend engine to ensure
 * any client-side preview calculations (if added) match the server.
 */
import { describe, it, expect } from 'vitest'

const STANDARD_HOURS = 162.85
const MIN_WAGE = 12.21

function roundTo2(n: number) {
  return Math.round(n * 100) / 100
}

function calcFulltime(hours: number, salary: number, minWage: number) {
  if (hours >= STANDARD_HOURS) {
    const overtimeHours = roundTo2(hours - STANDARD_HOURS)
    return {
      basePay: salary,
      overtimeHours,
      overtimePay: roundTo2(overtimeHours * minWage),
      underhours: 0,
    }
  } else {
    const basePay = roundTo2((salary * hours) / STANDARD_HOURS)
    return {
      basePay,
      overtimeHours: 0,
      overtimePay: 0,
      underhours: roundTo2(salary - basePay),
    }
  }
}

function calcRevenuBonus(revenue: number, tiers: [number, number][]) {
  const sorted = [...tiers].sort((a, b) => b[0] - a[0])
  for (const [threshold, bonus] of sorted) {
    if (revenue > threshold) return bonus
  }
  return 0
}

function calcParttimePay(hours: number, rate: number | null, minWage: number) {
  return roundTo2(hours * (rate ?? minWage))
}

describe('payroll engine (frontend)', () => {
  describe('calcFulltime', () => {
    it('exact standard hours — no overtime, no deduction', () => {
      const r = calcFulltime(162.85, 3000, MIN_WAGE)
      expect(r.basePay).toBe(3000)
      expect(r.overtimePay).toBe(0)
      expect(r.underhours).toBe(0)
    })

    it('under hours — proportional deduction', () => {
      const r = calcFulltime(100, 3000, MIN_WAGE)
      expect(r.basePay).toBeLessThan(3000)
      expect(r.underhours).toBeGreaterThan(0)
      expect(roundTo2(r.basePay + r.underhours)).toBe(3000)
    })

    it('overtime — base = salary + OT at min wage', () => {
      const r = calcFulltime(180, 3000, MIN_WAGE)
      expect(r.basePay).toBe(3000)
      expect(r.overtimeHours).toBe(roundTo2(180 - STANDARD_HOURS))
      expect(r.overtimePay).toBe(roundTo2(r.overtimeHours * MIN_WAGE))
    })

    it('zero hours', () => {
      const r = calcFulltime(0, 3000, MIN_WAGE)
      expect(r.basePay).toBe(0)
      expect(r.underhours).toBe(3000)
    })
  })

  describe('calcRevenueBonus', () => {
    const tiers: [number, number][] = [[50000, 500], [100000, 1000]]

    it('below all thresholds → 0', () => expect(calcRevenuBonus(20000, tiers)).toBe(0))
    it('hits lower tier', () => expect(calcRevenuBonus(60000, tiers)).toBe(500))
    it('hits upper tier', () => expect(calcRevenuBonus(110000, tiers)).toBe(1000))
    it('exactly at threshold → 0 (strictly greater)', () => expect(calcRevenuBonus(50000, tiers)).toBe(0))
    it('one above threshold', () => expect(calcRevenuBonus(50001, tiers)).toBe(500))
  })

  describe('calcParttimePay', () => {
    it('custom rate', () => expect(calcParttimePay(40, 15, MIN_WAGE)).toBe(600))
    it('null rate uses min wage', () => expect(calcParttimePay(40, null, MIN_WAGE)).toBe(roundTo2(40 * MIN_WAGE)))
    it('zero hours', () => expect(calcParttimePay(0, 15, MIN_WAGE)).toBe(0))
  })
})
