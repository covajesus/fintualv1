import type { Currency, ShareMode } from './portfolio'

export type RebalanceMode = 'FULL' | 'INVEST_ONLY'
export type OrderSide = 'BUY' | 'SELL'
export type OrderReason = 'NEW_POSITION' | 'UNDERWEIGHT' | 'OVERWEIGHT' | 'EXIT_POSITION'
export type WarningCode = 'ZERO_PRICE' | 'NO_TRADEABLE_STOCKS' | 'NO_FUNDS' | 'BELOW_ONE_SHARE'
export type SkipReason = 'BELOW_MIN_TRADE' | 'BELOW_DRIFT_TOLERANCE' | 'BELOW_ONE_SHARE'

export interface RebalanceOrder {
  symbol: string
  side: OrderSide
  quantity: string
  amount: string
  price: string
  current_weight_pct: string
  target_weight_pct: string
  reason: OrderReason
}

export interface RebalanceWarning {
  code: WarningCode
  symbol: string | null
  message: string
}

export interface SkippedSymbol {
  symbol: string
  reason: SkipReason
  diff_amount: string
}

export interface PositionValuation {
  symbol: string
  quantity: string
  price: string
  value: string
  current_weight_pct: string
  target_weight_pct: string
}

export interface RebalancePlan {
  mode: RebalanceMode
  share_mode: ShareMode
  currency: Currency
  cash_before: string
  cash_to_invest: string
  unallocated_cash: string
  total_value: string
  calculated_at: string
  expires_at: string
  orders: RebalanceOrder[]
  warnings: RebalanceWarning[]
  skipped: SkippedSymbol[]
  positions: PositionValuation[]
}

export interface CalculateRebalancePayload {
  mode: RebalanceMode
  cash_to_invest: string | null
}
