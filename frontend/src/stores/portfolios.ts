import { defineStore } from 'pinia'
import { ref } from 'vue'

import { ApiError } from '@/services/apiClient'
import { portfolioService } from '@/services/portfolioService'
import type { AllocationEntry, CreatePortfolioPayload, Portfolio } from '@/types/portfolio'
import type { RebalanceMode, RebalancePlan } from '@/types/rebalance'

/** Coordinates server state and API calls; components never fetch on their own. */
export const usePortfoliosStore = defineStore('portfolios', () => {
  const portfolios = ref<Portfolio[]>([])
  const current = ref<Portfolio | null>(null)
  const plan = ref<RebalancePlan | null>(null)
  const loading = ref(false)
  const saving = ref(false)
  const calculating = ref(false)
  const error = ref<string | null>(null)

  async function track<T>(flag: typeof loading, action: () => Promise<T>): Promise<T | null> {
    flag.value = true
    error.value = null
    try {
      return await action()
    } catch (caught) {
      error.value = caught instanceof ApiError ? caught.message : 'Ocurrió un error inesperado.'
      return null
    } finally {
      flag.value = false
    }
  }

  function replaceCurrent(portfolio: Portfolio) {
    current.value = portfolio
    plan.value = null
    const index = portfolios.value.findIndex((p) => p.id === portfolio.id)
    if (index >= 0) portfolios.value[index] = portfolio
    else portfolios.value.push(portfolio)
  }

  async function fetchAll() {
    const result = await track(loading, () => portfolioService.list())
    if (result) portfolios.value = result
  }

  async function fetchOne(id: string) {
    if (current.value?.id !== id) {
      current.value = null
      plan.value = null
    }
    const result = await track(loading, () => portfolioService.get(id))
    if (result) current.value = result
  }

  async function create(payload: CreatePortfolioPayload): Promise<Portfolio | null> {
    const result = await track(saving, () => portfolioService.create(payload))
    if (result) replaceCurrent(result)
    return result
  }

  async function saveAllocation(id: string, allocations: AllocationEntry[]): Promise<boolean> {
    const result = await track(saving, () => portfolioService.setAllocation(id, allocations))
    if (result) replaceCurrent(result)
    return result !== null
  }

  async function deposit(id: string, amount: string): Promise<boolean> {
    const currency = current.value?.currency ?? 'USD'
    const result = await track(saving, () => portfolioService.deposit(id, amount, currency))
    if (result) replaceCurrent(result)
    return result !== null
  }

  async function upsertHolding(id: string, symbol: string, quantity: string): Promise<boolean> {
    const currency = current.value?.currency ?? 'USD'
    const result = await track(saving, () =>
      portfolioService.upsertHolding(id, symbol, quantity, currency),
    )
    if (result) replaceCurrent(result)
    return result !== null
  }

  async function calculate(id: string, mode: RebalanceMode, cashToInvest: string | null) {
    plan.value = null
    const result = await track(calculating, () =>
      portfolioService.calculateRebalance(id, { mode, cash_to_invest: cashToInvest }),
    )
    plan.value = result
  }

  return {
    portfolios,
    current,
    plan,
    loading,
    saving,
    calculating,
    error,
    fetchAll,
    fetchOne,
    create,
    saveAllocation,
    deposit,
    upsertHolding,
    calculate,
  }
})
