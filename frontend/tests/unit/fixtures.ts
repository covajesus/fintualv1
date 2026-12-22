import type { Portfolio } from '@/types/portfolio'
import type { RebalancePlan } from '@/types/rebalance'

export function makePortfolio(overrides: Partial<Portfolio> = {}): Portfolio {
  return {
    id: 'p-1',
    name: 'Growth',
    currency: 'USD',
    share_mode: 'FRACTIONAL',
    cash: '1000.00',
    allocation: [
      { symbol: 'AAPL', percentage: '60' },
      { symbol: 'META', percentage: '40' },
    ],
    allocation_version: 1,
    holdings: [],
    ...overrides,
  }
}

export function makePlan(overrides: Partial<RebalancePlan> = {}): RebalancePlan {
  return {
    mode: 'FULL',
    share_mode: 'FRACTIONAL',
    currency: 'USD',
    cash_before: '0.00',
    cash_to_invest: '0.00',
    unallocated_cash: '0.00',
    total_value: '1000.00',
    calculated_at: '2026-12-21T15:00:00Z',
    expires_at: '2026-12-21T15:15:00Z',
    orders: [
      {
        symbol: 'META',
        side: 'SELL',
        quantity: '2',
        amount: '200.00',
        price: '100',
        current_weight_pct: '60',
        target_weight_pct: '40',
        reason: 'OVERWEIGHT',
      },
      {
        symbol: 'AAPL',
        side: 'BUY',
        quantity: '1',
        amount: '200.00',
        price: '200',
        current_weight_pct: '40',
        target_weight_pct: '60',
        reason: 'UNDERWEIGHT',
      },
    ],
    warnings: [],
    skipped: [],
    positions: [],
    ...overrides,
  }
}
