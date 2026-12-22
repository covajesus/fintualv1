import { describe, expect, it } from 'vitest'

import { fromScaled, isPositiveDecimal, isWholeNumber, toScaled } from '@/composables/decimal'
import { messageForError } from '@/composables/errorMessages'
import { formatMoney, formatPercent, formatPoints } from '@/composables/formatMoney'
import { normalizeSymbol, useAllocationForm } from '@/composables/useAllocationForm'

describe('decimal helpers', () => {
  it('sums percentages exactly without floats', () => {
    const total = ['33.3333', '33.3333', '33.3334'].reduce(
      (sum, value) => sum + (toScaled(value, 4) ?? 0n),
      0n,
    )
    expect(fromScaled(total, 4)).toBe('100')
    expect(fromScaled((toScaled('0.1', 4) ?? 0n) + (toScaled('0.2', 4) ?? 0n), 4)).toBe('0.3')
  })

  it('rejects invalid or over-precise values', () => {
    expect(toScaled('abc', 4)).toBeNull()
    expect(toScaled('1.23456', 4)).toBeNull()
    expect(toScaled('-5', 4)).toBe(-50000n)
    expect(fromScaled(-50000n, 4)).toBe('-5')
  })

  it.each([
    ['10', true],
    ['0.01', true],
    ['0', false],
    ['-1', false],
    ['x', false],
  ])('isPositiveDecimal(%s) = %s', (value, expected) => {
    expect(isPositiveDecimal(value)).toBe(expected)
  })

  it.each([
    ['3', true],
    ['3.0', true],
    ['3.5', false],
    ['-1', false],
  ])('isWholeNumber(%s) = %s', (value, expected) => {
    expect(isWholeNumber(value)).toBe(expected)
  })
})

describe('formatting', () => {
  it('formats money per currency', () => {
    expect(formatMoney('400', 'USD')).toContain('400')
    expect(formatMoney('400', 'USD')).toMatch(/US\$|\$/)
    expect(formatMoney('1234.5', 'EUR')).toMatch(/€|EUR/)
    expect(formatMoney('1234.5', 'EUR')).toContain('1.234,50')
    expect(formatMoney('10', 'GBP')).toMatch(/£|GBP/)
  })

  it('formats percentages', () => {
    expect(formatPercent('40.0000')).toBe('40%')
    expect(formatPoints('-60.00')).toBe('-60 pp')
    expect(formatPoints('1.50')).toBe('+1,5 pp')
    expect(formatPoints('0.00')).toBe('0 pp')
  })

  it('maps error codes to Spanish messages', () => {
    expect(messageForError('STALE_PRICE', 'x')).toMatch(/desactualizados/)
    expect(messageForError('VALIDATION_ERROR', 'amount: bad')).toContain('amount: bad')
    expect(messageForError('SOMETHING_NEW', '')).toBe('Ocurrió un error inesperado.')
  })
})

describe('useAllocationForm', () => {
  function fill(form: ReturnType<typeof useAllocationForm>, pairs: [string, string][]) {
    form.rows.value = pairs.map(([symbol, percentage], id) => ({ id, symbol, percentage }))
  }

  it('starts with two empty rows and cannot save', () => {
    const form = useAllocationForm()
    expect(form.rows.value).toHaveLength(2)
    expect(form.canSave.value).toBe(false)
  })

  it('accepts a valid 40/60 allocation and normalizes symbols', () => {
    const form = useAllocationForm()
    fill(form, [
      [' meta ', '40'],
      ['aapl', '60'],
    ])
    expect(form.total.value).toBe('100')
    expect(form.canSave.value).toBe(true)
    expect(form.toPayload()).toEqual([
      { symbol: 'META', percentage: '40' },
      { symbol: 'AAPL', percentage: '60' },
    ])
  })

  it('blocks a sum different from 100', () => {
    const form = useAllocationForm()
    fill(form, [
      ['META', '90'],
      ['AAPL', '60'],
    ])
    expect(form.total.value).toBe('150')
    expect(form.sumIsValid.value).toBe(false)
    expect(form.canSave.value).toBe(false)
  })

  it.each([
    ['-10', 'El porcentaje no puede ser negativo'],
    ['101', 'El porcentaje no puede superar 100'],
    ['abc', 'Porcentaje inválido'],
    ['', 'El porcentaje es obligatorio'],
    ['10.12345', 'Máximo 4 decimales'],
  ])('percentage %s -> %s', (percentage, message) => {
    const form = useAllocationForm()
    fill(form, [['META', percentage]])
    expect(form.errors.value[0]?.percentage).toBe(message)
    expect(form.canSave.value).toBe(false)
  })

  it('detects duplicates after normalization and empty/invalid symbols', () => {
    const form = useAllocationForm()
    fill(form, [
      ['aapl', '50'],
      ['AAPL', '50'],
      ['', '0'],
      ['BAD SYMBOL', '0'],
    ])
    expect(form.errors.value[0]?.symbol).toBe('Símbolo duplicado')
    expect(form.errors.value[2]?.symbol).toBe('El símbolo es obligatorio')
    expect(form.errors.value[3]?.symbol).toBe('Símbolo inválido')
  })

  it('adds and removes rows and loads initial values', () => {
    const form = useAllocationForm([{ symbol: 'MSFT', percentage: '100' }])
    expect(form.canSave.value).toBe(true)
    form.addRow()
    expect(form.rows.value).toHaveLength(2)
    form.removeRow(form.rows.value[1]!.id)
    expect(form.rows.value).toHaveLength(1)
    expect(normalizeSymbol(' brk.b ')).toBe('BRK.B')
  })
})
