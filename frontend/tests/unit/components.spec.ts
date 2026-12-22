import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AllocationDriftTable from '@/components/AllocationDriftTable.vue'
import AllocationForm from '@/components/AllocationForm.vue'
import DepositForm from '@/components/DepositForm.vue'
import HoldingForm from '@/components/HoldingForm.vue'
import HoldingsTable from '@/components/HoldingsTable.vue'
import PortfolioSummary from '@/components/PortfolioSummary.vue'
import RebalanceOrdersTable from '@/components/RebalanceOrdersTable.vue'
import RebalanceWarnings from '@/components/RebalanceWarnings.vue'

import { makePlan, makePortfolio } from './fixtures'

describe('AllocationForm', () => {
  async function fillRows(wrapper: ReturnType<typeof mount>, pairs: [string, string][]) {
    for (const [index, [symbol, pct]] of pairs.entries()) {
      await wrapper.get(`[data-testid="allocation-symbol-${index}"]`).setValue(symbol)
      await wrapper.get(`[data-testid="allocation-percentage-${index}"]`).setValue(pct)
    }
  }

  it('enables saving only when the sum is 100 and emits normalized entries', async () => {
    const wrapper = mount(AllocationForm)
    const save = wrapper.get('[data-testid="allocation-save"]')
    expect(save.attributes('disabled')).toBeDefined()

    await fillRows(wrapper, [
      ['meta', '40'],
      ['aapl', '50'],
    ])
    expect(wrapper.get('[data-testid="allocation-total"]').text()).toContain('90%')
    expect(save.attributes('disabled')).toBeDefined()

    await wrapper.get('[data-testid="allocation-percentage-1"]').setValue('60')
    expect(save.attributes('disabled')).toBeUndefined()
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('save')?.[0]).toEqual([
      [
        { symbol: 'META', percentage: '40' },
        { symbol: 'AAPL', percentage: '60' },
      ],
    ])
  })

  it('shows errors for negatives and duplicates', async () => {
    const wrapper = mount(AllocationForm)
    await fillRows(wrapper, [
      ['AAPL', '-10'],
      ['aapl', '110'],
    ])
    expect(wrapper.text()).toContain('El porcentaje no puede ser negativo')
    expect(wrapper.text()).toContain('Símbolo duplicado')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('save')).toBeUndefined()
  })

  it('adds and removes rows', async () => {
    const wrapper = mount(AllocationForm)
    await wrapper.get('[data-testid="allocation-add"]').trigger('click')
    expect(wrapper.findAll('[data-testid="allocation-row"]')).toHaveLength(3)
    await wrapper.get('[data-testid="allocation-remove-0"]').trigger('click')
    expect(wrapper.findAll('[data-testid="allocation-row"]')).toHaveLength(2)
  })

  it('normalizes the symbol on blur', async () => {
    const wrapper = mount(AllocationForm)
    const input = wrapper.get('[data-testid="allocation-symbol-0"]')
    await input.setValue(' msft ')
    await input.trigger('blur')
    expect((input.element as HTMLInputElement).value).toBe('MSFT')
  })
})

describe('DepositForm', () => {
  it.each(['0', '-5', 'abc', '1.234'])('blocks %s', async (amount) => {
    const wrapper = mount(DepositForm, { props: { currency: 'USD' } })
    await wrapper.get('[data-testid="deposit-amount"]').setValue(amount)
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('deposit')).toBeUndefined()
    expect(wrapper.get('[data-testid="deposit-submit"]').attributes('disabled')).toBeDefined()
  })

  it('emits a positive amount', async () => {
    const wrapper = mount(DepositForm, { props: { currency: 'USD' } })
    await wrapper.get('[data-testid="deposit-amount"]').setValue(' 1000 ')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('deposit')?.[0]).toEqual(['1000'])
  })
})

describe('HoldingForm', () => {
  it('requires whole quantities in WHOLE mode', async () => {
    const wrapper = mount(HoldingForm, { props: { shareMode: 'WHOLE' } })
    await wrapper.get('[data-testid="holding-symbol"]').setValue('meta')
    await wrapper.get('[data-testid="holding-quantity"]').setValue('1.5')
    expect(wrapper.get('[data-testid="holding-error"]').text()).toContain('acciones enteras')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('upsert')).toBeUndefined()

    await wrapper.get('[data-testid="holding-quantity"]').setValue('2')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('upsert')?.[0]).toEqual(['META', '2'])
  })

  it('accepts fractional quantities in FRACTIONAL mode', async () => {
    const wrapper = mount(HoldingForm, { props: { shareMode: 'FRACTIONAL' } })
    await wrapper.get('[data-testid="holding-symbol"]').setValue('AAPL')
    await wrapper.get('[data-testid="holding-quantity"]').setValue('1.5')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('upsert')?.[0]).toEqual(['AAPL', '1.5'])
  })
})

describe('HoldingsTable', () => {
  it('shows the empty state', () => {
    const wrapper = mount(HoldingsTable, { props: { holdings: [], currency: 'USD' } })
    expect(wrapper.get('[data-testid="holdings-empty"]').text()).toBe('Aún no tienes inversiones')
  })

  it('shows prices and weights when a calculation is available', () => {
    const wrapper = mount(HoldingsTable, {
      props: {
        currency: 'USD',
        holdings: [{ symbol: 'META', quantity: '6', asset_class: 'STOCK' }],
        positions: [
          {
            symbol: 'META',
            quantity: '6',
            price: '100',
            value: '600.00',
            current_weight_pct: '60',
            target_weight_pct: '40',
          },
        ],
      },
    })
    expect(wrapper.text()).toContain('META')
    expect(wrapper.text()).toContain('600')
    expect(wrapper.text()).toContain('60%')
  })
})

describe('RebalanceOrdersTable', () => {
  it('distinguishes BUY and SELL visually and shows unallocated cash', () => {
    const wrapper = mount(RebalanceOrdersTable, {
      props: { plan: makePlan({ share_mode: 'WHOLE', unallocated_cash: '50.00' }) },
    })
    const rows = wrapper.findAll('[data-testid="order-row"]')
    expect(rows[0]!.classes()).toContain('side-sell')
    expect(rows[0]!.text()).toContain('Vender')
    expect(rows[1]!.classes()).toContain('side-buy')
    expect(rows[1]!.text()).toContain('Comprar')
    const cash = wrapper.get('[data-testid="unallocated-cash"]')
    expect(cash.attributes('data-amount')).toBe('50.00')
    expect(cash.text()).toContain('acciones enteras')
  })

  it('renders skipped symbols and the empty state', () => {
    const wrapper = mount(RebalanceOrdersTable, {
      props: {
        plan: makePlan({
          orders: [],
          skipped: [{ symbol: 'META', reason: 'BELOW_MIN_TRADE', diff_amount: '0.40' }],
        }),
      },
    })
    expect(wrapper.find('[data-testid="no-orders"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="skipped-symbols"]').text()).toContain('monto mínimo')
  })
})

describe('RebalanceWarnings', () => {
  it('renders each warning in Spanish', () => {
    const wrapper = mount(RebalanceWarnings, {
      props: {
        warnings: [
          { code: 'ZERO_PRICE', symbol: 'META', message: 'x' },
          { code: 'NO_FUNDS', symbol: null, message: 'x' },
          { code: 'BELOW_ONE_SHARE', symbol: 'AAPL', message: 'x' },
          { code: 'NO_TRADEABLE_STOCKS', symbol: null, message: 'x' },
        ],
      },
    })
    const items = wrapper.findAll('li')
    expect(items).toHaveLength(4)
    expect(items[0]!.text()).toContain('META tiene precio 0')
    expect(items[1]!.attributes('data-code')).toBe('NO_FUNDS')
  })

  it('renders nothing without warnings', () => {
    const wrapper = mount(RebalanceWarnings, { props: { warnings: [] } })
    expect(wrapper.find('ul').exists()).toBe(false)
  })
})

describe('PortfolioSummary and AllocationDriftTable', () => {
  it('shows cash and total value from the plan', () => {
    const wrapper = mount(PortfolioSummary, {
      props: { portfolio: makePortfolio(), plan: makePlan({ total_value: '1234.50' }) },
    })
    expect(wrapper.get('[data-testid="summary-cash"]').text()).toContain('1.000')
    expect(wrapper.get('[data-testid="summary-total"]').text()).toContain('1.234')
  })

  it('computes drift between target and current weight', () => {
    const wrapper = mount(AllocationDriftTable, {
      props: {
        allocation: [{ symbol: 'META', percentage: '40' }],
        positions: [
          {
            symbol: 'META',
            quantity: '6',
            price: '100',
            value: '600.00',
            current_weight_pct: '60',
            target_weight_pct: '40',
          },
        ],
      },
    })
    expect(wrapper.text()).toContain('20.00 pp')
  })
})
