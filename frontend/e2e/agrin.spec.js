import { expect, test } from '@playwright/test'

test('mobile navigation, camera errors, image screening and offline queue', async ({ page, context, request }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', {
      value: async () => { throw new DOMException('Denied', 'NotAllowedError') },
    })
  })
  let savedField
  if (process.env.AGRIN_E2E_LEAF_FILE) {
    const origin = process.env.AGRIN_E2E_API || 'http://127.0.0.1:8000/api'
    const response = await request.post(origin + '/fields', {
      data: { name: 'Scan pilot field', farm_id: 'scan-e2e-' + Date.now() },
    })
    expect(response.status()).toBe(201)
    savedField = await response.json()
    await page.addInitScript(field => {
      localStorage.setItem('agrin_owned_fields', JSON.stringify([field]))
    }, savedField)
  }
  await page.goto('/crop-scanner')
  await expect(page.getByRole('navigation', { name: 'Mobile navigation' })).toBeVisible()
  await page.getByRole('button', { name: 'Open camera' }).click()
  await expect(page.getByRole('alert')).toContainText('Camera access is unavailable')
  const encoded = await page.evaluate(async () => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 224
    const context = canvas.getContext('2d')
    for (let y = 0; y < 224; y += 4) {
      for (let x = 0; x < 224; x += 4) {
        context.fillStyle = (x + y) % 8 === 0 ? '#386653' : '#658034'
        context.fillRect(x, y, 4, 4)
      }
    }
    return canvas.toDataURL('image/png').split(',')[1]
  })
  const image = process.env.AGRIN_E2E_LEAF_FILE || {
    name: 'fixture.png', mimeType: 'image/png', buffer: Buffer.from(encoded, 'base64'),
  }
  await page.locator('input[type=file]').first().setInputFiles(image)
  await page.getByRole('button', { name: 'Screen for disease' }).click()
  await expect(page.getByRole('dialog', { name: 'Scan result' })).toBeVisible()
  if (process.env.AGRIN_E2E_LEAF_FILE) {
    await expect(page.getByRole('dialog')).toContainText('Preliminary screening')
    await page.getByLabel('Select a field').selectOption(savedField.field_id)
    await page.getByRole('button', { name: 'Save observation' }).click()
    await expect(page.getByText('Observation saved.')).toBeVisible()
  } else {
    await expect(page.getByRole('dialog')).toContainText('The trained model is currently unavailable.')
  }
  await page.getByRole('button', { name: 'Close' }).click()
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => true))
  await expect.poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true)
  if (process.env.AGRIN_E2E_LEAF_FILE) {
    await page.getByRole('button', { name: 'Download offline crop model' }).click()
    await expect(page.getByText('Offline crop identification is ready.')).toBeVisible({ timeout: 12000 })
  }
  await context.setOffline(true)
  await page.getByRole('button', { name: 'Queue photo' }).click()
  await expect(page.getByText('Queued scans')).toBeVisible()
  await page.reload({ waitUntil: 'domcontentloaded' })
  await expect(page.getByText('Queued scans')).toBeVisible()
  if (process.env.AGRIN_E2E_LEAF_FILE) {
    await page.locator('input[type=file]').first().setInputFiles(image)
    await page.getByRole('button', { name: 'Identify crop on this device' }).click()
    await expect(page.getByRole('dialog')).toContainText('Processed on this device')
    await expect(page.getByRole('dialog')).toContainText('tomato')
    console.log(await page.getByText('Processed on this device').innerText())
    await page.getByRole('button', { name: 'Close' }).click()
  }
  await context.setOffline(false)
  if (process.env.AGRIN_E2E_LEAF_FILE) {
    await expect(page.getByRole('button', { name: 'Scan result' })).toBeVisible()
  } else {
    await expect(page.getByText('Waiting for connection or model availability')).toBeVisible()
  }
  await page.getByRole('button', { name: 'Remove' }).click()
  await expect(page.getByText('Queued scans')).toHaveCount(0)
})

test('authenticated device monitor receives persisted synthetic readings over SSE', async ({ page, request }) => {
  const origin = process.env.AGRIN_E2E_API || 'http://127.0.0.1:8000/api'
  const farmId = 'e2e-' + Date.now()
  const registration = await request.post(origin + '/devices/register', {
    data: { farm_id: farmId, name: 'Wokwi E2E', hardware_profile: 'WOKWI_SIMULATION' },
  })
  expect(registration.status()).toBe(201)
  const { device_id: id, api_key: token } = await registration.json()
  await page.goto('/devices')
  await page.getByLabel('Device ID').fill(id)
  await page.getByLabel('Device token').fill(token)
  const stream = page.waitForResponse(response => response.url().endsWith('/stream') && response.status() === 200)
  await page.getByRole('button', { name: 'Connect' }).click()
  await stream
  await expect(page.getByText('Waiting for the first telemetry packet.')).toBeVisible()
  const payload = await request.post(origin + '/telemetry/ingest', {
    headers: { 'X-Device-Token': token },
    data: {
      farm_id: farmId, device_id: id, timestamp: new Date().toISOString(), sequence_number: 42,
      measurements: [{
        sensor_type: 'SOIL_MOISTURE', parameter_name: 'soil_moisture', calibrated_value: 46.2,
        unit: '%', data_source: 'SYNTHETIC',
      }],
    },
  })
  expect(payload.status()).toBe(201)
  await expect(page.getByText('46.2')).toBeVisible({ timeout: 8000 })
  await expect(page.getByText('Simulated readings')).toBeVisible()
})

test('field access, event persistence and missing irrigation evidence', async ({ page, request }) => {
  const origin = process.env.AGRIN_E2E_API || 'http://127.0.0.1:8000/api'
  const response = await request.post(origin + '/fields', {
    data: { name: 'North field', farm_id: 'field-e2e-' + Date.now(), soil_type: 'black' },
  })
  expect(response.status()).toBe(201)
  const field = await response.json()
  await page.goto('/fields/' + field.field_id)
  await page.getByLabel('Field access key').fill(field.field_token)
  await page.getByRole('button', { name: 'Connect', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'North field' })).toBeVisible()
  await page.getByRole('tab', { name: 'Timeline' }).click()
  await page.getByLabel('Event type').selectOption('soil_organic_carbon')
  await page.getByLabel('Notes').fill('Carbon sample from north border')
  await page.getByLabel('Soil organic carbon (%)').fill('0.72')
  await page.getByRole('button', { name: 'Log event' }).click()
  await expect(page.getByText('Carbon sample from north border')).toBeVisible()
  await page.getByRole('tab', { name: 'Irrigation', exact: true }).click()
  await page.getByRole('button', { name: 'Calculate water balance' }).click()
  await expect(page.getByText('Insufficient data')).toBeVisible()
})
