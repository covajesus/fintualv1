<script setup lang="ts">
import { formatMoney } from '@/composables/formatMoney'
import type { Portfolio } from '@/types/portfolio'
import type { RebalancePlan } from '@/types/rebalance'

defineProps<{ portfolio: Portfolio; plan?: RebalancePlan | null }>()
</script>

<template>
  <section class="card summary" data-testid="portfolio-summary">
    <div>
      <h2>{{ portfolio.name }}</h2>
      <p class="hint">
        {{ portfolio.currency }} ·
        {{ portfolio.share_mode === 'FRACTIONAL' ? 'Acciones fraccionarias' : 'Acciones enteras' }}
      </p>
    </div>
    <dl>
      <dt>Efectivo</dt>
      <dd data-testid="summary-cash">{{ formatMoney(portfolio.cash, portfolio.currency) }}</dd>
      <dt>Valor total</dt>
      <dd data-testid="summary-total">
        {{ plan ? formatMoney(plan.total_value, portfolio.currency) : '—' }}
      </dd>
    </dl>
  </section>
</template>
