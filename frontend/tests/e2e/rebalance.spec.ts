import { expect, type Page, test } from '@playwright/test'

/** Demo prices served by the backend's InMemoryPriceProvider: META $350, AAPL $200. */

async function createPortfolio(page: Page, name: string, mode: 'fractional' | 'whole') {
  await page.goto('/')
  await page.getByTestId('portfolio-name').fill(name)
  await page.getByTestId('portfolio-currency').selectOption('USD')
  await page.getByTestId(`mode-${mode}`).check()
  await page.getByTestId('create-portfolio').click()
  await expect(page).toHaveURL(/\/portfolios\/.+\/onboarding$/)
}

async function fillAllocation(page: Page, rows: [string, string][]) {
  for (const [index, [symbol, pct]] of rows.entries()) {
    await page.getByTestId(`allocation-symbol-${index}`).fill(symbol)
    await page.getByTestId(`allocation-percentage-${index}`).fill(pct)
  }
}

async function onboard(page: Page, name: string, mode: 'fractional' | 'whole') {
  await createPortfolio(page, name, mode)
  await fillAllocation(page, [
    ['META', '40'],
    ['AAPL', '60'],
  ])
  await page.getByTestId('allocation-save').click()
  await expect(page.getByTestId('allocation-saved')).toContainText('META')
  await page.getByTestId('deposit-amount').fill('1000')
  await page.getByTestId('deposit-submit').click()
  await expect(page).toHaveURL(/\/portfolios\/[^/]+$/)
  await expect(page.getByTestId('summary-cash')).toContainText('1.000')
}

function order(page: Page, side: 'BUY' | 'SELL', symbol: string) {
  return page.locator(`[data-testid="order-row"][data-side="${side}"][data-symbol="${symbol}"]`)
}

test('fractional onboarding: 40/60 with $1,000 buys $400 META and $600 AAPL', async ({ page }) => {
  await onboard(page, 'E2E fraccional', 'fractional')

  await page.getByTestId('rebalance-mode').selectOption('FULL')
  await page.getByTestId('rebalance-calculate').click()

  await expect(order(page, 'BUY', 'META')).toHaveAttribute('data-amount', '400.00')
  await expect(order(page, 'BUY', 'AAPL')).toHaveAttribute('data-amount', '600.00')
  await expect(order(page, 'BUY', 'META')).toHaveClass(/side-buy/)
  await expect(page.locator('[data-testid="order-row"][data-side="SELL"]')).toHaveCount(0)
  await expect(page.getByTestId('unallocated-cash')).toHaveAttribute('data-amount', '0.00')
  await expect(page.getByTestId('api-error')).toHaveCount(0)
  await expect(page.locator('.error')).toHaveCount(0)
})

test('allocation that does not sum 100 cannot be saved', async ({ page }) => {
  await createPortfolio(page, 'E2E suma inválida', 'fractional')
  await fillAllocation(page, [
    ['META', '90'],
    ['AAPL', '60'],
  ])
  await expect(page.getByTestId('allocation-total')).toContainText('150%')
  await expect(page.getByTestId('allocation-save')).toBeDisabled()
})

test('whole shares: META $350 leaves visible residual cash', async ({ page }) => {
  await onboard(page, 'E2E enteras', 'whole')
  await page.getByTestId('rebalance-calculate').click()

  await expect(order(page, 'BUY', 'META')).toHaveAttribute('data-amount', '350.00')
  await expect(order(page, 'BUY', 'AAPL')).toHaveAttribute('data-amount', '600.00')
  await expect(page.getByTestId('unallocated-cash')).toHaveAttribute('data-amount', '50.00')
  await expect(page.getByTestId('unallocated-cash')).toContainText('acciones enteras')
})

test('invest only never sells, even when a position is overweight', async ({ page }) => {
  await onboard(page, 'E2E solo invertir', 'fractional')
  await page.getByTestId('holding-symbol').fill('META')
  await page.getByTestId('holding-quantity').fill('5')
  await page.getByTestId('holding-submit').click()
  await expect(page.getByTestId('holdings-table')).toContainText('META')

  await page.getByTestId('rebalance-mode').selectOption('INVEST_ONLY')
  await page.getByTestId('rebalance-cash').fill('500')
  await page.getByTestId('rebalance-calculate').click()

  await expect(order(page, 'BUY', 'AAPL')).toBeVisible()
  await expect(page.locator('[data-testid="order-row"][data-side="SELL"]')).toHaveCount(0)
})
