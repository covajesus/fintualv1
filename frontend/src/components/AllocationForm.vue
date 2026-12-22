<script setup lang="ts">
import { useAllocationForm } from '@/composables/useAllocationForm'
import type { AllocationEntry } from '@/types/portfolio'

const props = defineProps<{ initial?: AllocationEntry[] | null; saving?: boolean }>()
const emit = defineEmits<{ save: [entries: AllocationEntry[]] }>()

const { rows, errors, total, sumIsValid, canSave, addRow, removeRow, toPayload } =
  useAllocationForm(props.initial ?? null)

function submit() {
  if (canSave.value) emit('save', toPayload())
}
</script>

<template>
  <form class="card" data-testid="allocation-form" @submit.prevent="submit">
    <h3>Asignación objetivo</h3>
    <p class="hint">Define qué porcentaje del portafolio quieres en cada acción.</p>
    <div v-for="(row, index) in rows" :key="row.id" class="row" data-testid="allocation-row">
      <label>
        Símbolo
        <input
          v-model="row.symbol"
          :data-testid="`allocation-symbol-${index}`"
          placeholder="AAPL"
          autocomplete="off"
          @blur="row.symbol = row.symbol.trim().toUpperCase()"
        />
        <small v-if="errors[row.id]?.symbol" class="error">{{ errors[row.id]?.symbol }}</small>
      </label>
      <label>
        Porcentaje (%)
        <input
          v-model="row.percentage"
          :data-testid="`allocation-percentage-${index}`"
          inputmode="decimal"
          placeholder="40"
        />
        <small v-if="errors[row.id]?.percentage" class="error">
          {{ errors[row.id]?.percentage }}
        </small>
      </label>
      <button
        type="button"
        class="secondary"
        :data-testid="`allocation-remove-${index}`"
        :disabled="rows.length === 1"
        @click="removeRow(row.id)"
      >
        Quitar
      </button>
    </div>
    <div class="actions">
      <button type="button" class="secondary" data-testid="allocation-add" @click="addRow">
        Agregar acción
      </button>
      <span :class="['total', sumIsValid ? 'ok' : 'error']" data-testid="allocation-total">
        Total: {{ total }}%
        <template v-if="!sumIsValid">(debe sumar 100%)</template>
      </span>
      <button type="submit" data-testid="allocation-save" :disabled="!canSave || saving">
        {{ saving ? 'Guardando…' : 'Guardar asignación' }}
      </button>
    </div>
  </form>
</template>
