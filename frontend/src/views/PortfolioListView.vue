<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { formatMoney } from '@/composables/formatMoney'
import { usePortfoliosStore } from '@/stores/portfolios'
import { CURRENCIES, type Currency, type ShareMode } from '@/types/portfolio'

const store = usePortfoliosStore()
const { portfolios, loading, saving, error } = storeToRefs(store)
const router = useRouter()

const name = ref('')
const currency = ref<Currency>('USD')
const shareMode = ref<ShareMode>('FRACTIONAL')
const nameError = ref<string | null>(null)

onMounted(() => store.fetchAll())

async function createPortfolio() {
  const trimmed = name.value.trim()
  nameError.value = trimmed ? null : 'El nombre es obligatorio'
  if (nameError.value) return
  const created = await store.create({
    name: trimmed,
    currency: currency.value,
    share_mode: shareMode.value,
  })
  if (created) await router.push({ name: 'onboarding', params: { id: created.id } })
}
</script>

<template>
  <div class="grid">
    <form class="card" data-testid="create-portfolio-form" @submit.prevent="createPortfolio">
      <h2>Nuevo portafolio</h2>
      <label>
        Nombre
        <input
          v-model="name"
          data-testid="portfolio-name"
          maxlength="100"
          placeholder="Mi ahorro"
        />
        <small v-if="nameError" class="error">{{ nameError }}</small>
      </label>
      <label>
        Moneda
        <select v-model="currency" data-testid="portfolio-currency">
          <option v-for="option in CURRENCIES" :key="option" :value="option">{{ option }}</option>
        </select>
      </label>
      <fieldset>
        <legend>Modo de acciones</legend>
        <label class="inline">
          <input
            v-model="shareMode"
            type="radio"
            value="FRACTIONAL"
            data-testid="mode-fractional"
          />
          Fraccionarias
        </label>
        <label class="inline">
          <input v-model="shareMode" type="radio" value="WHOLE" data-testid="mode-whole" />
          Enteras
        </label>
        <p class="hint" data-testid="share-mode-hint">
          {{
            shareMode === 'FRACTIONAL'
              ? 'Fraccionarias: se invierte el monto exacto, aunque compres parte de una acción.'
              : 'Enteras: solo acciones completas; puede quedar un saldo en efectivo sin invertir.'
          }}
        </p>
      </fieldset>
      <button type="submit" data-testid="create-portfolio" :disabled="saving">
        {{ saving ? 'Creando…' : 'Crear portafolio' }}
      </button>
    </form>

    <section class="card">
      <h2>Mis portafolios</h2>
      <p v-if="error" class="error" role="alert" data-testid="api-error">{{ error }}</p>
      <p v-if="loading">Cargando…</p>
      <p v-else-if="portfolios.length === 0" class="empty">Aún no tienes portafolios.</p>
      <ul v-else class="portfolio-list">
        <li v-for="portfolio in portfolios" :key="portfolio.id">
          <RouterLink :to="{ name: 'portfolio', params: { id: portfolio.id } }">
            {{ portfolio.name }}
          </RouterLink>
          <span class="hint">
            {{ formatMoney(portfolio.cash, portfolio.currency) }} en efectivo ·
            {{ portfolio.share_mode === 'FRACTIONAL' ? 'Fraccionarias' : 'Enteras' }}
          </span>
        </li>
      </ul>
    </section>
  </div>
</template>
