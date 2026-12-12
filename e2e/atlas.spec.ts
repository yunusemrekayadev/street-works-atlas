import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const tileStyle = 'https://tiles.openfreemap.org/styles/positron'

async function useTestBasemap(page: Page) {
  await page.route(tileStyle, (route) => route.fulfill({
    json: {
      version: 8, sources: {},
      layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#e6ebe5' } }],
    },
  }))
}

test('shows the real API results and supports keyboard selection and overlap navigation', async ({ page }) => {
  await useTestBasemap(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Plan around street works.' })).toBeVisible()
  await expect(page.locator('.summary dd')).toHaveText(['6', '2', '2'])
  const closure = page.getByRole('button', { name: /Kemeraltı resurfacing/ })
  await closure.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading', { name: 'Work details' })).toBeFocused()
  await expect(page.getByRole('heading', { name: 'Overlapping works' })).toBeVisible()
  await expect(page.locator('.overlaps')).toContainText('16 Dec')
  await page.locator('.overlaps').getByRole('button', { name: 'Tophane tram repairs' }).click()
  await expect(page.getByRole('button', { name: /Tophane tram repairs/ }).first()).toHaveAttribute('aria-expanded', 'true')
  await expect(page).toHaveURL(/work=tophane/)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Work details' })).toBeVisible()
  await page.getByRole('button', { name: 'Close details' }).click()
  await expect(page.getByRole('button', { name: /Tophane tram repairs/ })).toBeFocused()
})

test('filters by district and dates, and renders a selectable MapLibre work segment', async ({ page }) => {
  await useTestBasemap(page)
  await page.goto('/')
  await page.getByLabel('District').selectOption('besiktas')
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect(page.locator('.summary dd')).toHaveText(['1', '0', '0'])
  await expect(page.getByRole('button', { name: /Dolmabahçe curb repairs/ })).toBeVisible()
  const canvas = page.getByLabel('Istanbul work segments')
  await expect(canvas).toBeVisible()
  await page.getByRole('button', { name: 'Fit shown works' }).click()
  const box = await canvas.boundingBox()
  expect(box).not.toBeNull()
  const position = { x: box!.width / 2 - 7, y: box!.height / 2 - 5 }
  await expect.poll(async () => {
    await canvas.hover({ position: { x: position.x + 1, y: position.y } })
    await canvas.hover({ position })
    return canvas.evaluate((element) => element.style.cursor)
  }).toBe('pointer')
  await canvas.click({ position })
  await expect(page.getByRole('heading', { name: 'Work details' })).toBeVisible()
  await page.getByLabel('From', { exact: true }).fill('2026-12-22')
  await page.getByLabel('Through').fill('2026-12-21')
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect(page.getByRole('alert')).toContainText('valid start and end date')
  await page.getByLabel('Through').fill('2026-12-23')
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect(page.getByText('No works match these filters.')).toBeVisible()
  await page.getByRole('button', { name: 'Reset filters' }).click()
  await expect(page.locator('.summary dd')).toHaveText(['6', '2', '2'])
})

test('localizes the mobile interface and keeps the accessible list available without vector tiles', async ({ page }) => {
  await page.route(tileStyle, (route) => route.abort())
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await page.getByRole('button', { name: 'Türkçe' }).click()
  await expect(page.locator('html')).toHaveAttribute('lang', 'tr')
  await expect(page.getByRole('heading', { name: 'Yol çalışmalarına göre plan yapın.' })).toBeVisible()
  await expect(page.getByText('Sokak haritası yüklenemiyor.', { exact: false })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Planlı çalışmalar' })).toBeVisible()
  await expect(page.getByRole('button', { name: /Kemeraltı asfalt yenilemesi/ })).toBeVisible()
  await expect(page).toHaveURL(/lang=tr/)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  expect(results.violations).toEqual([])
})

test('recovers from a failed request without reloading the page', async ({ page }) => {
  await useTestBasemap(page)
  await page.route('**/api/atlas?*', (route) => route.fulfill({ status: 503 }), { times: 1 })
  await page.goto('/')
  await expect(page.getByRole('alert')).toContainText('could not be loaded')
  await page.getByRole('button', { name: 'Try again' }).click()
  await expect(page.locator('.summary dd')).toHaveText(['6', '2', '2'])
})
