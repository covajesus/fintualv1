<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import AllocationForm from '@/components/AllocationForm.vue'
import DepositForm from '@/components/DepositForm.vue'
import { formatMoney } from '@/composables/formatMoney'
import { usePortfolio } from '@/composables/usePortfolio'

const props = defineProps<{ id: string }>()
const router = useRouter()
const { portfolio, loading, saving, error, hasAllocation, hasFunds, saveAllocation, deposit } =
  usePortfolio(() => props.id)

const step = computed(() => (!hasAllocation.value ? 1 : !hasFunds.value ? 2 : 3))

async function onDeposit(amount: string) {
  if (await deposit(amount)) await router.push({ name: 'portfolio', params: { id: props.id } })
}
</script>

<template>
  <div>
    <p v-if="error" class="error" role="alert" data-testid="api-error">{{ error }}</p>
    <p v-if="loading && !portfolio">Cargando…</p>
    <template v-if="portfolio">
      <h2>Configura «{{ portfolio.name }}»</h2>
      <ol class="steps">
        <li :class="{ active: step === 1, done: step > 1 }">Define tu asignación</li>
        <li :class="{ active: step === 2, done: step > 2 }">Haz tu primer depósito</li>
        <li :class="{ active: step === 3 }">Calcula tu rebalanceo</li>
      </ol>

      <AllocationForm v-if="step === 1" :saving="saving" @save="saveAllocation" />

      <template v-else-if="step === 2">
        <p data-testid="allocation-saved">
          Asignación guardada:
          {{ portfolio.allocation?.map((a) => `${a.symbol} ${a.percentage}%`).join(' · ') }}
        </p>
        <DepositForm
          title="Primer depósito"
          :currency="portfolio.currency"
          :submitting="saving"
          @deposit="onDeposit"
        />
      </template>

      <p v-else>
        Tu portafolio ya tiene asignación y {{ formatMoney(portfolio.cash, portfolio.currency) }}
        en efectivo.
        <RouterLink :to="{ name: 'portfolio', params: { id } }" data-testid="go-to-portfolio">
          Ir al portafolio
        </RouterLink>
      </p>
    </template>
  </div>
</template>
