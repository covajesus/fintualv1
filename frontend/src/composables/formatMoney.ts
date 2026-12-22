const LOCALE = 'es-CL'

/** Display-only formatting; API values remain strings everywhere else. */
export function formatMoney(amount: string, currency: string): string {
  return new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(amount))
}

export function formatQuantity(quantity: string): string {
  return new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 8 }).format(Number(quantity))
}

export function formatPercent(points: string): string {
  return `${new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 2 }).format(Number(points))}%`
}

/** Percentage-point difference, always signed (e.g. "+1,5 pp", "-60 pp"). */
export function formatPoints(points: string): string {
  return `${new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 2, signDisplay: 'exceptZero' }).format(Number(points))} pp`
}

export function formatPrice(price: string, currency: string): string {
  return new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 8,
  }).format(Number(price))
}
