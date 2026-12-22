<script setup lang="ts">
import type { RebalanceWarning, WarningCode } from '@/types/rebalance'

defineProps<{ warnings: RebalanceWarning[] }>()

const MESSAGES: Record<WarningCode, (symbol: string | null) => string> = {
  ZERO_PRICE: (s) => `${s} tiene precio 0: no se compra ni se vende en este plan.`,
  NO_TRADEABLE_STOCKS: () =>
    'Ninguna acción asignada se puede operar. El efectivo queda sin invertir.',
  NO_FUNDS: () => 'No hay fondos para invertir. Deposita dinero para comenzar.',
  BELOW_ONE_SHARE: (s) =>
    `El objetivo de ${s} no alcanza para comprar una acción entera; el dinero queda en caja.`,
}
</script>

<template>
  <ul v-if="warnings.length" class="warnings" data-testid="rebalance-warnings">
    <li
      v-for="warning in warnings"
      :key="`${warning.code}-${warning.symbol ?? ''}`"
      :data-code="warning.code"
    >
      {{ MESSAGES[warning.code](warning.symbol) }}
    </li>
  </ul>
</template>
