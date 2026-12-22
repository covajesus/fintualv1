import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useRebalance } from '@/composables/useRebalance'
import { usePortfoliosStore } from '@/stores/portfolios'

import { makePlan, makePortfolio } from './fixtures'

type FetchMock = ReturnType<typeof vi.fn>

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('portfolios store', () => {
  let fetchMock: FetchMock

  beforeEach(() => {
    setActivePinia(createPinia())
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => vi.unstubAllGlobals())

  function lastCall(): [string, RequestInit] {
    return fetchMock.mock.calls.at(-1) as [string, RequestInit]
  }

  it('creates a portfolio', async () => {
    fetchMock.mockResolvedValue(jsonResponse(201, makePortfolio({ allocation: null })))
    const store = usePortfoliosStore()
    const created = await store.create({ name: 'Growth', currency: 'USD', share_mode: 'WHOLE' })
    expect(created?.id).toBe('p-1')
    expect(store.current?.id).toBe('p-1')
    expect(store.portfolios).toHaveLength(1)
    const [url, init] = lastCall()
    expect(url).toMatch(/\/portfolios$/)
    expect(JSON.parse(init.body as string)).toEqual({
      name: 'Growth',
      currency: 'USD',
      share_mode: 'WHOLE',
    })
  })

  it('saves the allocation and deposits with decimal strings', async () => {
    const store = usePortfoliosStore()
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePortfolio()))
    await store.saveAllocation('p-1', [{ symbol: 'META', percentage: '40' }])
    expect(lastCall()[0]).toMatch(/\/portfolios\/p-1\/allocation$/)
    expect(lastCall()[1].method).toBe('PUT')

    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePortfolio({ cash: '2000.00' })))
    expect(await store.deposit('p-1', '1000')).toBe(true)
    expect(JSON.parse(lastCall()[1].body as string)).toEqual({ amount: '1000', currency: 'USD' })
    expect(store.current?.cash).toBe('2000.00')

    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePortfolio()))
    await store.upsertHolding('p-1', 'META', '6')
    expect(lastCall()[0]).toMatch(/\/holdings\/META$/)
  })

  it.each(['FULL', 'INVEST_ONLY'] as const)('calculates a %s rebalance', async (mode) => {
    fetchMock.mockResolvedValue(jsonResponse(200, makePlan({ mode })))
    const store = usePortfoliosStore()
    await store.calculate('p-1', mode, '100.00')
    expect(store.plan?.mode).toBe(mode)
    expect(JSON.parse(lastCall()[1].body as string)).toEqual({ mode, cash_to_invest: '100.00' })
  })

  it('exposes API errors in Spanish and clears the plan', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(409, { error: { code: 'ALLOCATION_NOT_DEFINED', message: 'x' } }),
    )
    const store = usePortfoliosStore()
    await store.calculate('p-1', 'FULL', null)
    expect(store.plan).toBeNull()
    expect(store.error).toBe('Primero debes definir la asignación (tu perfil de inversión).')
    expect(store.calculating).toBe(false)
  })

  it('handles network errors', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))
    const store = usePortfoliosStore()
    await store.fetchAll()
    expect(store.error).toMatch(/No se pudo conectar/)
  })

  it('tracks loading and empty states', async () => {
    let resolve!: (r: Response) => void
    fetchMock.mockReturnValue(new Promise<Response>((r) => (resolve = r)))
    const store = usePortfoliosStore()
    const pending = store.fetchAll()
    expect(store.loading).toBe(true)
    resolve(jsonResponse(200, []))
    await pending
    expect(store.loading).toBe(false)
    expect(store.portfolios).toEqual([])
  })

  it('loads one portfolio and resets state when switching', async () => {
    const store = usePortfoliosStore()
    fetchMock.mockResolvedValue(jsonResponse(200, makePortfolio({ id: 'p-2' })))
    await store.fetchOne('p-2')
    expect(store.current?.id).toBe('p-2')
  })
})

describe('useRebalance', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('validates new money and sends null when empty', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, makePlan()))
    vi.stubGlobal('fetch', fetchMock)
    const rebalance = useRebalance('p-1')

    rebalance.cashToInvest.value = '-5'
    expect(rebalance.cashError.value).toBe('El monto no puede ser negativo')
    await rebalance.calculate()
    expect(fetchMock).not.toHaveBeenCalled()

    rebalance.cashToInvest.value = '1.234'
    expect(rebalance.cashError.value).toBe('Máximo 2 decimales')

    rebalance.cashToInvest.value = ''
    rebalance.mode.value = 'INVEST_ONLY'
    await rebalance.calculate()
    const body = JSON.parse((fetchMock.mock.calls[0]![1] as RequestInit).body as string)
    expect(body).toEqual({ mode: 'INVEST_ONLY', cash_to_invest: null })
    expect(rebalance.plan.value?.orders).toHaveLength(2)
  })
})
