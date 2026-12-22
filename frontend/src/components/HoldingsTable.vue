<script setup lang="ts">
import { computed } from 'vue'

import { formatMoney, formatPercent, formatPrice, formatQuantity } from '@/composables/formatMoney'
import type { HoldingEntry } from '@/types/portfolio'
import type { PositionValuation } from '@/types/rebalance'

const props = defineProps<{
  holdings: HoldingEntry[]
  positions?: PositionValuation[] | null
  currency: string
}>()

const rows = computed(() => {
  const bySymbol = new Map((props.positions ?? []).map((p) => [p.symbol, p]))
  return props.holdings.map((holding) => ({ holding, position: bySymbol.get(holding.symbol) }))
})
</script>

<template>
  <section class="card" data-testid="holdings-table">
    <h3>Posiciones</h3>
    <p v-if="holdings.length === 0" class="empty" data-testid="holdings-empty">
      Aún no tienes inversiones
    </p>
    <table v-else>
      <thead>
        <tr>
          <th>Símbolo</th>
          <th>Cantidad</th>
          <th>Precio</th>
          <th>Valor</th>
          <th>Peso actual</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="{ holding, position } in rows" :key="holding.symbol">
          <td>{{ holding.symbol }}</td>
          <td>{{ formatQuantity(holding.quantity) }}</td>
          <td>{{ position ? formatPrice(position.price, currency) : '—' }}</td>
          <td>{{ position ? formatMoney(position.value, currency) : '—' }}</td>
          <td>{{ position ? formatPercent(position.current_weight_pct) : '—' }}</td>
        </tr>
      </tbody>
    </table>
    <p v-if="holdings.length && !positions" class="hint">
      Los precios y pesos aparecen al calcular un rebalanceo.
    </p>
  </section>
</template>
