import { chromium } from '@playwright/test'

/**
 * Captures the README screenshots against a running stack
 * (`./scripts/tasks.ps1 up-memory` or `make up-memory`).
 */
const BASE = process.env.APP_URL ?? 'http://localhost:5173'
const OUT = '../docs/images'

async function main() {
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } })

  await page.goto(BASE)
  await page.getByTestId('portfolio-name').fill('Mi portafolio')
  await page.getByTestId('portfolio-currency').selectOption('USD')
  await page.getByTestId('mode-fractional').check()
  await page.getByTestId('create-portfolio').click()

  await page.getByTestId('allocation-symbol-0').fill('META')
  await page.getByTestId('allocation-percentage-0').fill('40')
  await page.getByTestId('allocation-symbol-1').fill('AAPL')
  await page.getByTestId('allocation-percentage-1').fill('60')
  await page.screenshot({ path: `${OUT}/onboarding-allocation.png`, fullPage: true })
  await page.getByTestId('allocation-save').click()
  await page.getByTestId('deposit-amount').fill('1000')
  await page.getByTestId('deposit-submit').click()

  await page.getByTestId('rebalance-calculate').click()
  await page.getByTestId('order-row').first().waitFor()
  await page.screenshot({ path: `${OUT}/rebalance-plan.png`, fullPage: true })

  await browser.close()
}

main().catch((error: unknown) => {
  console.error(error)
  process.exit(1)
})
