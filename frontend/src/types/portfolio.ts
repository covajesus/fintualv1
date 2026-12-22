/** API DTOs. Decimal values stay as strings exactly as the backend sends them. */

export type Currency = 'USD' | 'EUR' | 'GBP'
export type ShareMode = 'FRACTIONAL' | 'WHOLE'

export const CURRENCIES: readonly Currency[] = ['USD', 'EUR', 'GBP']

export interface AllocationEntry {
  symbol: string
  percentage: string
}

export interface HoldingEntry {
  symbol: string
  quantity: string
  asset_class: string
}

export interface Portfolio {
  id: string
  name: string
  currency: Currency
  share_mode: ShareMode
  cash: string
  allocation: AllocationEntry[] | null
  allocation_version: number
  holdings: HoldingEntry[]
}

export interface CreatePortfolioPayload {
  name: string
  currency: Currency
  share_mode: ShareMode
}

export interface ApiErrorBody {
  error: { code: string; message: string }
}
