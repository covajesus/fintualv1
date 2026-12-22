<script setup lang="ts">
import { computed, ref } from 'vue'

import { decimalPlaces, isDecimal, isWholeNumber } from '@/composables/decimal'
import { normalizeSymbol } from '@/composables/useAllocationForm'
import type { ShareMode } from '@/types/portfolio'

const props = defineProps<{ shareMode: ShareMode; submitting?: boolean }>()
const emit = defineEmits<{ upsert: [symbol: string, quantity: string] }>()

const symbol = ref('')
const quantity = ref('')

const symbolError = computed(() =>
  /^[A-Z0-9.-]{1,12}$/.test(normalizeSymbol(symbol.value)) ? null : 'Símbolo inválido',
)
const quantityError = computed(() => {
  const value = quantity.value.trim()
  if (!isDecimal(value)) return 'Cantidad inválida'
  if (value.startsWith('-')) return 'La cantidad no puede ser negativa'
  if (props.shareMode === 'WHOLE' && !isWholeNumber(value))
    return 'Este portafolio solo admite acciones enteras'
  if (decimalPlaces(value) > 8) return 'Máximo 8 decimales'
  return null
})

function submit() {
  if (symbolError.value || quantityError.value) return
  emit('upsert', normalizeSymbol(symbol.value), quantity.value.trim())
  symbol.value = ''
  quantity.value = ''
}
</script>

<template>
  <form class="card" data-testid="holding-form" @submit.prevent="submit">
    <h3>Cargar posición (demo)</h3>
    <p class="hint">Fija la cantidad que ya tienes de una acción. Usa 0 para eliminarla.</p>
    <div class="row">
      <label>
        Símbolo
        <input v-model="symbol" data-testid="holding-symbol" placeholder="META" />
        <small v-if="symbol && symbolError" class="error">{{ symbolError }}</small>
      </label>
      <label>
        Cantidad
        <input v-model="quantity" data-testid="holding-quantity" inputmode="decimal" />
        <small v-if="quantity && quantityError" class="error" data-testid="holding-error">
          {{ quantityError }}
        </small>
      </label>
      <button
        type="submit"
        data-testid="holding-submit"
        :disabled="submitting || Boolean(symbolError || quantityError)"
      >
        Guardar
      </button>
    </div>
  </form>
</template>
