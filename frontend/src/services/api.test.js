import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

beforeEach(() => {
  vi.resetModules()
})

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('FastAPI URL and response routing', () => {
  it.each([
    ['/api', '/api/crops'],
    ['https://backend.example/', 'https://backend.example/api/crops'],
    ['https://backend.example/api/', 'https://backend.example/api/crops'],
  ])('normalizes %s', async (base, expected) => {
    vi.stubEnv('VITE_API_BASE_URL', base)
    const fetch = vi.fn(async () => Response.json({ crops: [] }))
    vi.stubGlobal('fetch', fetch)
    const { getCrops } = await import('./api')
    await expect(getCrops()).resolves.toEqual({ crops: [] })
    expect(fetch.mock.calls[0][0]).toBe(expected)
  })

  it('rejects SPA HTML returned to an API request', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('<html>App</html>', {
      headers: { 'Content-Type': 'text/html' },
    })))
    const { getCrops } = await import('./api')
    await expect(getCrops()).rejects.toMatchObject({ code: 'INVALID_CONTENT_TYPE' })
  })

  it('rejects malformed JSON', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('{', {
      headers: { 'Content-Type': 'application/json' },
    })))
    const { getCrops } = await import('./api')
    await expect(getCrops()).rejects.toMatchObject({ code: 'INVALID_JSON' })
  })

  it('keeps device credentials in a request header', async () => {
    const fetch = vi.fn(async () => Response.json({}))
    vi.stubGlobal('fetch', fetch)
    const { getLatestTelemetry } = await import('./api')
    await getLatestTelemetry('device-id', 'device-token')
    expect(fetch.mock.calls[0][0]).not.toContain('device-token')
    expect(fetch.mock.calls[0][1].headers['X-Device-Token']).toBe('device-token')
  })
})
