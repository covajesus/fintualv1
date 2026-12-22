/**
 * Decimal-string helpers for form validation. They work on scaled integers
 * (BigInt) so "0.1" + "0.2" is exactly "0.3" — no binary floats involved.
 */

const DECIMAL_PATTERN = /^-?\d+(\.\d+)?$/

export function isDecimal(value: string): boolean {
  return DECIMAL_PATTERN.test(value.trim())
}

export function decimalPlaces(value: string): number {
  const [, fraction = ''] = value.trim().split('.')
  return fraction.length
}

/** "12.5" with scale 4 -> 125000n. Returns null for anything that is not a decimal. */
export function toScaled(value: string, scale: number): bigint | null {
  const text = value.trim()
  if (!isDecimal(text) || decimalPlaces(text) > scale) return null
  const negative = text.startsWith('-')
  const [whole = '0', fraction = ''] = text.replace('-', '').split('.')
  const scaled = BigInt(whole + fraction.padEnd(scale, '0'))
  return negative ? -scaled : scaled
}

export function fromScaled(value: bigint, scale: number): string {
  const negative = value < 0n
  const digits = (negative ? -value : value).toString().padStart(scale + 1, '0')
  const whole = digits.slice(0, digits.length - scale)
  const fraction = digits.slice(digits.length - scale).replace(/0+$/, '')
  return `${negative ? '-' : ''}${whole}${fraction ? `.${fraction}` : ''}`
}

export function isPositiveDecimal(value: string): boolean {
  return isDecimal(value) && Number(value) > 0 && !/^-/.test(value.trim())
}

export function isWholeNumber(value: string): boolean {
  return /^\d+(\.0+)?$/.test(value.trim())
}
