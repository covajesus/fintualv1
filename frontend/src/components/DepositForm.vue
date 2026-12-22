<script setup lang="ts">
import { computed, ref } from 'vue'

import { decimalPlaces, isDecimal, isPositiveDecimal } from '@/composables/decimal'

defineProps<{ currency: string; submitting?: boolean; title?: string }>()
const emit = defineEmits<{ deposit: [amount: string] }>()

const amount = ref('')
const touched = ref(false)

const error = computed(() => {
  const value = amount.value.trim()
  if (!value) return 'Ingresa un monto'
  if (!isDecimal(value)) return 'Ingresa un monto válido'
  if (!isPositiveDecimal(value)) return 'El depósito debe ser mayor que cero'
  if (decimalPlaces(value) > 2) return 'Máximo 2 decimales'
  return null
})

function submit() {
  touched.value = true
  if (error.value) return
  emit('deposit', amount.value.trim())
  amount.value = ''
  touched.value = false
}
</script>

<template>
  <form class="card" data-testid="deposit-form" @submit.prevent="submit">
    <h3>{{ title ?? 'Depositar' }}</h3>
    <label>
      Monto ({{ currency }})
      <input v-model="amount" data-testid="deposit-amount" inputmode="decimal" placeholder="1000" />
      <small v-if="touched && error" class="error" data-testid="deposit-error">{{ error }}</small>
    </label>
    <button type="submit" data-testid="deposit-submit" :disabled="submitting || Boolean(error)">
      {{ submitting ? 'Depositando…' : 'Depositar' }}
    </button>
  </form>
</template>
