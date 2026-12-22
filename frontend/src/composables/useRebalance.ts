import { storeToRefs } from 'pinia'
import { computed, type MaybeRefOrGetter, ref, toValue } from 'vue'

import { usePortfoliosStore } from '@/stores/portfolios'
import type { RebalanceMode } from '@/types/rebalance'

import { decimalPlaces, isDecimal } from './decimal'

/** Rebalance form state (mode + optional new money) and the calculate action. */
export function useRebalance(id: MaybeRefOrGetter<string>) {
  const store = usePortfoliosStore()
  const { plan, calculating } = storeToRefs(store)
  const mode = ref<RebalanceMode>('FULL')
  const cashToInvest = ref('')

  const cashError = computed(() => {
    const value = cashToInvest.value.trim()
    if (!value) return null
    if (!isDecimal(value)) return 'Ingresa un monto válido'
    if (value.startsWith('-')) return 'El monto no puede ser negativo'
    if (decimalPlaces(value) > 2) return 'Máximo 2 decimales'
    return null
  })

  async function calculate() {
    if (cashError.value) return
    const value = cashToInvest.value.trim()
    await store.calculate(toValue(id), mode.value, value || null)
  }

  return { mode, cashToInvest, cashError, plan, calculating, calculate }
}
