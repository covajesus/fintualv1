import { storeToRefs } from 'pinia'
import { computed, type MaybeRefOrGetter, toValue, watch } from 'vue'

import { usePortfoliosStore } from '@/stores/portfolios'

/** Loads one portfolio by id and exposes derived onboarding states. */
export function usePortfolio(id: MaybeRefOrGetter<string>) {
  const store = usePortfoliosStore()
  const { current, loading, saving, error } = storeToRefs(store)

  watch(
    () => toValue(id),
    (value) => {
      if (value) void store.fetchOne(value)
    },
    { immediate: true },
  )

  const hasAllocation = computed(() => Boolean(current.value?.allocation?.length))
  const hasFunds = computed(
    () => Number(current.value?.cash ?? 0) > 0 || (current.value?.holdings.length ?? 0) > 0,
  )

  return {
    portfolio: current,
    loading,
    saving,
    error,
    hasAllocation,
    hasFunds,
    saveAllocation: (entries: Parameters<typeof store.saveAllocation>[1]) =>
      store.saveAllocation(toValue(id), entries),
    deposit: (amount: string) => store.deposit(toValue(id), amount),
    upsertHolding: (symbol: string, quantity: string) =>
      store.upsertHolding(toValue(id), symbol, quantity),
  }
}
