<script setup lang="ts">
import { computed } from 'vue'

import { formatPercent, formatPoints } from '@/composables/formatMoney'
import type { AllocationEntry } from '@/types/portfolio'
import type { PositionValuation } from '@/types/rebalance'

const props = defineProps<{
  allocation: AllocationEntry[]
  positions?: PositionValuation[] | null
}>()

const rows = computed(() => {
  const bySymbol = new Map((props.positions ?? []).map((p) => [p.symbol, p]))
  const symbols = new Set([...props.allocation.map((a) => a.symbol), ...bySymbol.keys()])
  const targets = new Map(props.allocation.map((a) => [a.symbol, a.percentage]))
  return [...symbols].sort().map((symbol) => {
    const target = targets.get(symbol) ?? '0'
    const current = bySymbol.get(symbol)?.current_weight_pct ?? null
    const drift = current === null ? null : (Number(current) - Number(target)).toFixed(2)
    return { symbol, target, current, drift }
  })
})
</script>

<template>
  <section class="card" data-testid="allocation-drift">
    <h3>Objetivo vs. actual</h3>
    <table>
      <thead>
        <tr>
          <th>Símbolo</th>
          <th>Peso objetivo</th>
          <th>Peso actual</th>
          <th>Desvío</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.symbol">
          <td>{{ row.symbol }}</td>
          <td>{{ formatPercent(row.target) }}</td>
          <td>{{ row.current === null ? '—' : formatPercent(row.current) }}</td>
          <td>{{ row.drift === null ? '—' : formatPoints(row.drift) }}</td>
        </tr>
      </tbody>
    </table>
    <div v-if="$slots.default" class="card-actions">
      <slot />
    </div>
  </section>
</template>
