import { computed, ref } from 'vue'

import type { AllocationEntry } from '@/types/portfolio'

import { fromScaled, isDecimal, toScaled } from './decimal'

const SYMBOL_PATTERN = /^[A-Z0-9.-]{1,12}$/
const SCALE = 4
const HUNDRED = toScaled('100', SCALE) as bigint

export interface AllocationRow {
  id: number
  symbol: string
  percentage: string
}

export interface RowErrors {
  symbol?: string
  percentage?: string
}

export function normalizeSymbol(symbol: string): string {
  return symbol.trim().toUpperCase()
}

export function useAllocationForm(initial: AllocationEntry[] | null = null) {
  let nextId = 0
  const makeRow = (symbol = '', percentage = ''): AllocationRow => ({
    id: nextId++,
    symbol,
    percentage,
  })
  const rows = ref<AllocationRow[]>(
    initial?.length
      ? initial.map((entry) => makeRow(entry.symbol, entry.percentage))
      : [makeRow(), makeRow()],
  )

  const errors = computed<Record<number, RowErrors>>(() => {
    const counts = new Map<string, number>()
    for (const row of rows.value) {
      const symbol = normalizeSymbol(row.symbol)
      counts.set(symbol, (counts.get(symbol) ?? 0) + 1)
    }
    const result: Record<number, RowErrors> = {}
    for (const row of rows.value) {
      const rowErrors: RowErrors = {}
      const symbol = normalizeSymbol(row.symbol)
      if (!symbol) rowErrors.symbol = 'El símbolo es obligatorio'
      else if (!SYMBOL_PATTERN.test(symbol)) rowErrors.symbol = 'Símbolo inválido'
      else if ((counts.get(symbol) ?? 0) > 1) rowErrors.symbol = 'Símbolo duplicado'

      const pct = row.percentage.trim()
      const scaled = toScaled(pct, SCALE)
      if (!pct) rowErrors.percentage = 'El porcentaje es obligatorio'
      else if (!isDecimal(pct)) rowErrors.percentage = 'Porcentaje inválido'
      else if (pct.startsWith('-')) rowErrors.percentage = 'El porcentaje no puede ser negativo'
      else if (scaled === null) rowErrors.percentage = 'Máximo 4 decimales'
      else if (scaled > HUNDRED) rowErrors.percentage = 'El porcentaje no puede superar 100'

      if (rowErrors.symbol || rowErrors.percentage) result[row.id] = rowErrors
    }
    return result
  })

  const totalScaled = computed(() =>
    rows.value.reduce((sum, row) => sum + (toScaled(row.percentage, SCALE) ?? 0n), 0n),
  )
  const total = computed(() => fromScaled(totalScaled.value, SCALE))
  const sumIsValid = computed(() => totalScaled.value === HUNDRED)
  const hasErrors = computed(() => Object.keys(errors.value).length > 0)
  const canSave = computed(() => rows.value.length > 0 && !hasErrors.value && sumIsValid.value)

  function addRow() {
    rows.value.push(makeRow())
  }

  function removeRow(id: number) {
    rows.value = rows.value.filter((row) => row.id !== id)
  }

  function toPayload(): AllocationEntry[] {
    return rows.value.map((row) => ({
      symbol: normalizeSymbol(row.symbol),
      percentage: row.percentage.trim(),
    }))
  }

  return { rows, errors, total, sumIsValid, hasErrors, canSave, addRow, removeRow, toPayload }
}
