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

export function formatPrice(price: string, currency: string): string {
  return new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 8,
  }).format(Number(price))
}
