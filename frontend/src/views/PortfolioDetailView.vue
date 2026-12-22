<script setup lang="ts">
import { computed, ref } from 'vue'

import AllocationDriftTable from '@/components/AllocationDriftTable.vue'
import AllocationForm from '@/components/AllocationForm.vue'
import DepositForm from '@/components/DepositForm.vue'
import HoldingForm from '@/components/HoldingForm.vue'
import HoldingsTable from '@/components/HoldingsTable.vue'
import PortfolioSummary from '@/components/PortfolioSummary.vue'
import RebalanceOrdersTable from '@/components/RebalanceOrdersTable.vue'
import RebalanceWarnings from '@/components/RebalanceWarnings.vue'
import { usePortfolio } from '@/composables/usePortfolio'
import { useRebalance } from '@/composables/useRebalance'

const props = defineProps<{ id: string }>()
const { portfolio, loading, saving, error, hasAllocation, saveAllocation, deposit, upsertHolding } =
  usePortfolio(() => props.id)
const { mode, cashToInvest, cashError, plan, calculating, calculate } = useRebalance(() => props.id)

const editingAllocation = ref(false)
const positions = computed(() => plan.value?.positions ?? null)

async function onSaveAllocation(entries: Parameters<typeof saveAllocation>[0]) {
  if (await saveAllocation(entries)) editingAllocation.value = false
}
</script>

<template>
  <div>
    <p v-if="error" class="error" role="alert" data-testid="api-error">{{ error }}</p>
    <p v-if="loading && !portfolio">Cargando…</p>

    <template v-if="portfolio">
      <PortfolioSummary :portfolio="portfolio" :plan="plan" />

      <section v-if="!hasAllocation" class="card notice" data-testid="no-allocation">
        <p>Aún no defines tu asignación. Es el primer paso para poder rebalancear.</p>
        <RouterLink :to="{ name: 'onboarding', params: { id } }">Definir asignación</RouterLink>
      </section>

      <div class="grid">
        <div>
          <AllocationDriftTable
            v-if="portfolio.allocation && !editingAllocation"
            :allocation="portfolio.allocation"
            :positions="positions"
          >
            <button
              v-if="hasAllocation"
              class="secondary"
              data-testid="edit-allocation"
              @click="editingAllocation = true"
            >
              Cambiar asignación
            </button>
          </AllocationDriftTable>
          <AllocationForm
            v-if="editingAllocation"
            :initial="portfolio.allocation"
            :saving="saving"
            @save="onSaveAllocation"
          />
          <HoldingsTable
            :holdings="portfolio.holdings"
            :positions="positions"
            :currency="portfolio.currency"
          />
        </div>
        <div>
          <DepositForm :currency="portfolio.currency" :submitting="saving" @deposit="deposit" />
          <HoldingForm
            :share-mode="portfolio.share_mode"
            :submitting="saving"
            @upsert="upsertHolding"
          />
        </div>
      </div>

      <form class="card" data-testid="rebalance-form" @submit.prevent="calculate">
        <h3>Rebalancear</h3>
        <div class="row">
          <label>
            Modo
            <select v-model="mode" data-testid="rebalance-mode">
              <option value="FULL">Completo (compra y vende)</option>
              <option value="INVEST_ONLY">Solo invertir (nunca vende)</option>
            </select>
          </label>
          <label>
            Dinero nuevo a invertir (opcional)
            <input
              v-model="cashToInvest"
              data-testid="rebalance-cash"
              inputmode="decimal"
              placeholder="0.00"
            />
            <small v-if="cashError" class="error">{{ cashError }}</small>
          </label>
          <button
            type="submit"
            data-testid="rebalance-calculate"
            :disabled="calculating || Boolean(cashError) || !hasAllocation"
          >
            {{ calculating ? 'Calculando…' : 'Calcular' }}
          </button>
        </div>
      </form>

      <template v-if="plan">
        <RebalanceWarnings :warnings="plan.warnings" />
        <RebalanceOrdersTable :plan="plan" />
      </template>
    </template>
  </div>
</template>
