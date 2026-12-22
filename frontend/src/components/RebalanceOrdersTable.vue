<script setup lang="ts">
import { formatMoney, formatPercent, formatPrice, formatQuantity } from '@/composables/formatMoney'
import type { OrderReason, RebalancePlan, SkipReason } from '@/types/rebalance'

defineProps<{ plan: RebalancePlan }>()

const REASONS: Record<OrderReason, string> = {
  NEW_POSITION: 'Nueva posición',
  UNDERWEIGHT: 'Bajo el objetivo',
  OVERWEIGHT: 'Sobre el objetivo',
  EXIT_POSITION: 'Salir de la posición',
}
const SKIPS: Record<SkipReason, string> = {
  BELOW_MIN_TRADE: 'Diferencia menor al monto mínimo de operación',
  BELOW_DRIFT_TOLERANCE: 'Dentro de la tolerancia de desvío',
  BELOW_ONE_SHARE: 'No alcanza para una acción entera',
}
</script>

<template>
  <section class="card" data-testid="rebalance-orders">
    <h3>Órdenes sugeridas</h3>
    <p v-if="plan.orders.length === 0" class="empty" data-testid="no-orders">
      No se requieren órdenes: el portafolio ya está en su objetivo.
    </p>
    <table v-else>
      <thead>
        <tr>
          <th>Operación</th>
          <th>Símbolo</th>
          <th>Cantidad</th>
          <th>Monto</th>
          <th>Precio</th>
          <th>Peso actual</th>
          <th>Peso objetivo</th>
          <th>Motivo</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="order in plan.orders"
          :key="`${order.side}-${order.symbol}`"
          :class="order.side === 'BUY' ? 'side-buy' : 'side-sell'"
          data-testid="order-row"
          :data-side="order.side"
          :data-symbol="order.symbol"
          :data-amount="order.amount"
        >
          <td>{{ order.side === 'BUY' ? 'Comprar' : 'Vender' }}</td>
          <td>{{ order.symbol }}</td>
          <td>{{ formatQuantity(order.quantity) }}</td>
          <td>{{ formatMoney(order.amount, plan.currency) }}</td>
          <td>{{ formatPrice(order.price, plan.currency) }}</td>
          <td>{{ formatPercent(order.current_weight_pct) }}</td>
          <td>{{ formatPercent(order.target_weight_pct) }}</td>
          <td>{{ REASONS[order.reason] }}</td>
        </tr>
      </tbody>
    </table>

    <p class="unallocated" data-testid="unallocated-cash" :data-amount="plan.unallocated_cash">
      Efectivo sin invertir después del plan:
      <strong>{{ formatMoney(plan.unallocated_cash, plan.currency) }}</strong>
      <span v-if="plan.share_mode === 'WHOLE' && Number(plan.unallocated_cash) > 0" class="hint">
        (en modo acciones enteras puede quedar un saldo menor al precio de una acción)
      </span>
    </p>

    <div v-if="plan.skipped.length" data-testid="skipped-symbols">
      <h4>Símbolos omitidos</h4>
      <ul>
        <li v-for="skipped in plan.skipped" :key="skipped.symbol" :data-reason="skipped.reason">
          {{ skipped.symbol }}: {{ SKIPS[skipped.reason] }} (diferencia
          {{ formatMoney(skipped.diff_amount, plan.currency) }})
        </li>
      </ul>
    </div>
    <p class="hint">
      Plan calculado con precios del {{ new Date(plan.calculated_at).toLocaleString('es-CL') }}. Es
      una recomendación: si los precios cambian, vuelve a calcular.
    </p>
  </section>
</template>
