import type { AllocationEntry, CreatePortfolioPayload, Portfolio } from '@/types/portfolio'
import type { CalculateRebalancePayload, RebalancePlan } from '@/types/rebalance'

import { request } from './apiClient'

const path = (id: string) => `/portfolios/${encodeURIComponent(id)}`

export const portfolioService = {
  list: () => request<Portfolio[]>('GET', '/portfolios'),
  get: (id: string) => request<Portfolio>('GET', path(id)),
  create: (payload: CreatePortfolioPayload) => request<Portfolio>('POST', '/portfolios', payload),
  setAllocation: (id: string, allocations: AllocationEntry[]) =>
    request<Portfolio>('PUT', `${path(id)}/allocation`, { allocations }),
  deposit: (id: string, amount: string, currency: string) =>
    request<Portfolio>('POST', `${path(id)}/deposits`, { amount, currency }),
  upsertHolding: (id: string, symbol: string, quantity: string, currency: string) =>
    request<Portfolio>('PUT', `${path(id)}/holdings/${encodeURIComponent(symbol)}`, {
      quantity,
      currency,
    }),
  calculateRebalance: (id: string, payload: CalculateRebalancePayload) =>
    request<RebalancePlan>('POST', `${path(id)}/rebalances/calculate`, payload),
}

export type PortfolioService = typeof portfolioService
