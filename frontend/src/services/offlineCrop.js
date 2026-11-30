import { env, InferenceSession, Tensor } from 'onnxruntime-web/wasm'
import wasmURL from 'onnxruntime-web/ort-wasm-simd-threaded.wasm?url'
import { downloadCropModel, getOfflineCropManifest } from './api'

const cacheName = 'agrin-offline-crop-v1'
const metadataPath = '/__agrin_offline_crop/active.json'
const modelPath = checksum => '/__agrin_offline_crop/' + checksum
const maxBytes = 64 * 1024 * 1024
let session
let sessionVersion

env.wasm.numThreads = 1
env.wasm.wasmPaths = { wasm: wasmURL }

export async function installedCropModel() {
  if (!window.isSecureContext || !window.caches || !window.WebAssembly) return null
  const cache = await caches.open(cacheName)
  const metadata = await cache.match(metadataPath)
  if (!metadata) return null
  const manifest = await metadata.json()
  return await cache.match(modelPath(manifest.sha256)) ? manifest : null
}

export async function installCropModel() {
  const manifest = await getOfflineCropManifest()
  if (manifest.size_bytes > maxBytes || !/^[a-f0-9]{64}$/.test(manifest.sha256)) throw new Error('Invalid crop model bundle')
  const [buffer, wasm] = await Promise.all([downloadCropModel(manifest.sha256), fetch(wasmURL)])
  if (!wasm.ok || buffer.byteLength !== manifest.size_bytes) throw new Error('Incomplete crop model download')
  const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer))
  const fingerprint = Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('')
  if (fingerprint !== manifest.sha256) throw new Error('Crop model checksum did not match')
  const cache = await caches.open(cacheName)
  await cache.put(wasmURL, wasm)
  await prepareSession(buffer, manifest.sha256)
  await cache.put(modelPath(manifest.sha256), new Response(buffer))
  await cache.put(metadataPath, Response.json(manifest))
  const oldFiles = (await cache.keys()).filter(request =>
    new URL(request.url).pathname.startsWith('/__agrin_offline_crop/') &&
    ![metadataPath, modelPath(manifest.sha256)].includes(new URL(request.url).pathname)
  )
  await Promise.all(oldFiles.map(request => cache.delete(request)))
  return manifest
}

async function prepareSession(buffer, version) {
  if (sessionVersion === version) return
  await session?.release()
  session = null
  sessionVersion = null
  session = await InferenceSession.create(new Uint8Array(buffer), { executionProviders: ['wasm'] })
  sessionVersion = version
}

function pixels(canvas, width, height) {
  const resized = document.createElement('canvas')
  resized.width = width
  resized.height = height
  const context = resized.getContext('2d', { willReadFrequently: true })
  context.drawImage(canvas, 0, 0, width, height)
  return context.getImageData(0, 0, width, height).data
}

function quality(canvas) {
  const ratio = Math.min(1, 256 / Math.max(canvas.width, canvas.height))
  const width = Math.round(canvas.width * ratio)
  const height = Math.round(canvas.height * ratio)
  const image = pixels(canvas, width, height)
  const gray = new Float32Array(width * height)
  let exposure = 0
  for (let i = 0; i < gray.length; i += 1) {
    gray[i] = image[4 * i] * 0.299 + image[4 * i + 1] * 0.587 + image[4 * i + 2] * 0.114
    exposure += gray[i]
  }
  exposure /= gray.length
  const issues = []
  if (Math.min(canvas.width, canvas.height) < 160) issues.push('LOW_RESOLUTION')
  if (exposure < 28 || exposure > 230) issues.push('POOR_EXPOSURE')
  if (width > 2 && height > 2) {
    let sum = 0
    let squares = 0
    for (let y = 1; y < height - 1; y += 1) {
      for (let x = 1; x < width - 1; x += 1) {
        const i = y * width + x
        const edge = gray[i - 1] + gray[i + 1] + gray[i - width] + gray[i + width] - 4 * gray[i]
        sum += edge
        squares += edge * edge
      }
    }
    const count = (width - 2) * (height - 2)
    if (squares / count - (sum / count) ** 2 < 18) issues.push('POSSIBLE_BLUR')
  }
  return { width: canvas.width, height: canvas.height, issues }
}

export async function identifyOffline(canvas, manifest) {
  const imageQuality = quality(canvas)
  const common = {
    model_version: manifest.version, image_quality: imageQuality, inference_location: 'device',
  }
  if (imageQuality.issues.length) return { ...common, status: 'REVIEW_REQUIRED' }
  if (sessionVersion !== manifest.sha256) {
    const cache = await caches.open(cacheName)
    const file = await cache.match(modelPath(manifest.sha256))
    if (!file) throw new Error('The offline crop model is missing')
    await prepareSession(await file.arrayBuffer(), manifest.sha256)
  }
  const side = manifest.input_size
  const rgba = pixels(canvas, side, side)
  const area = side * side
  const tensor = new Float32Array(area * 3)
  for (let i = 0; i < area; i += 1) {
    for (let c = 0; c < 3; c += 1) {
      tensor[c * area + i] = (rgba[4 * i + c] / 255 - manifest.mean[c]) / manifest.std[c]
    }
  }
  const start = performance.now()
  const output = await session.run({ [session.inputNames[0]]: new Tensor('float32', tensor, [1, 3, side, side]) })
  const runtimeMs = performance.now() - start
  const scores = Array.from(output[session.outputNames[0]].data, value => value / manifest.temperature)
  if (scores.length !== manifest.labels.length || !scores.every(Number.isFinite)) throw new Error('Invalid browser model output')
  const max = Math.max(...scores)
  const adjusted = scores.map(score => Math.exp(score - max))
  const sum = adjusted.reduce((total, score) => total + score, 0)
  const top = manifest.labels.map((label, index) => ({ ...label, confidence: adjusted[index] / sum }))
    .sort((left, right) => right.confidence - left.confidence)
  if (top[0].crop === 'unknown') return { ...common, status: 'UNSUPPORTED_CROP' }
  if (top[0].confidence < manifest.threshold) return { ...common, status: 'REVIEW_REQUIRED' }
  return { ...common, ...top[0], status: 'ASSESSED', top_predictions: top.slice(0, 3), runtimeMs }
}
