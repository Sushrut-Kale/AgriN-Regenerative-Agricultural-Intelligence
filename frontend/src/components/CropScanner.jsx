import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { readScanQueue, writeScanQueue, removeQueuedScan } from '../services/scanQueue'
import { getSavedFields } from '../services/fieldKeys'
import { Camera, ImagePlus, RotateCw, SwitchCamera } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext'
import { analyzeLeaf, getVisionModels, saveCropScan } from '../services/api'
import { Sheet, SheetContent, SheetDescription, SheetTitle } from './ui/sheet'

const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']

function stopTracks(stream) {
  stream?.getTracks().forEach(track => track.stop())
}

function jpeg(canvas) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(blob => {
      if (blob) resolve(new File([blob], 'leaf.jpg', { type: blob.type }))
      else reject(new Error('Canvas encoding failed'))
    }, 'image/jpeg', 0.86)
  })
}

function drawEditedImage(canvas, img, rotation, crop) {
  const width = Math.round(img.naturalWidth * crop / 100)
  const height = Math.round(img.naturalHeight * crop / 100)
  const scale = Math.min(1, 1440 / Math.max(width, height))
  const sideways = rotation % 180 !== 0
  canvas.width = Math.max(1, Math.round(scale * (sideways ? height : width)))
  canvas.height = Math.max(1, Math.round(scale * (sideways ? width : height)))
  const context = canvas.getContext('2d', { alpha: false })
  context.fillStyle = 'white'
  context.fillRect(0, 0, canvas.width, canvas.height)
  context.translate(canvas.width / 2, canvas.height / 2)
  context.rotate(rotation * Math.PI / 180)
  context.drawImage(img, (img.naturalWidth - width) / 2, (img.naturalHeight - height) / 2, width, height,
    -width * scale / 2, -height * scale / 2, width * scale, height * scale)
}

export default function CropScanner() {
  const { t, language } = useLanguage()
  const video = useRef(null)
  const canvas = useRef(null)
  const cameraRequest = useRef(0)
  const stream = useRef(null)
  const facing = useRef('environment')
  const [streaming, setStreaming] = useState(false)
  const [switchable, setSwitchable] = useState(false)
  const [photo, setPhoto] = useState(null)
  const [preview, setPreview] = useState('')
  const [rotation, setRotation] = useState(0)
  const [crop, setCrop] = useState(100)
  const [ready, setReady] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [models, setModels] = useState(null)
  const [open, setOpen] = useState(false)
  const [submitted, setSubmitted] = useState(null)
  const [fieldId, setFieldId] = useState('')
  const [saveStatus, setSaveStatus] = useState('')
  const [queue, setQueue] = useState([])
  const [queueError, setQueueError] = useState('')
  const [syncing, setSyncing] = useState(false)
  const [queueRevision, setQueueRevision] = useState(0)
  const [offlineModel, setOfflineModel] = useState(null)
  const [offlineStatus, setOfflineStatus] = useState('')
  const fields = getSavedFields()

  useEffect(() => {
    let active = true
    let locked = false
    async function synchronize() {
      if (locked) return
      locked = true
      setSyncing(true)
      try {
        const current = await readScanQueue()
        if (active) setQueue(current)
        if (navigator.onLine) {
          for (const entry of current) {
            if ((!entry.bytes && !entry.file) || !active) continue
            const file = entry.bytes ? new File([entry.bytes], 'leaf.jpg', { type: 'image/jpeg' }) : entry.file
            const result = await analyzeLeaf(file, entry.task)
            if (['MODEL_NOT_DEPLOYED', 'PROVIDER_UNAVAILABLE'].includes(result.status)) continue
            await writeScanQueue({ id: entry.id, task: entry.task, result })
          }
        }
        const updated = await readScanQueue()
        if (active) setQueue(updated)
      } catch {
        if (active) setQueueError('scan_queue_error')
      } finally {
        locked = false
        if (active) setSyncing(false)
      }
    }
    window.addEventListener('online', synchronize)
    void synchronize()
    return () => {
      active = false
      window.removeEventListener('online', synchronize)
    }
  }, [queueRevision])


  function closeCamera() {
    cameraRequest.current += 1
    stopTracks(stream.current)
    stream.current = null
    if (video.current) video.current.srcObject = null
    setStreaming(false)
  }

  useEffect(() => {
    let active = true
    getVisionModels().then(data => { if (active) setModels(data) }).catch(() => {})
    if (window.isSecureContext && 'caches' in window) {
      caches.has('agrin-offline-crop-v1').then(exists => exists ? import('../services/offlineCrop').then(module => module.installedCropModel()) : null)
        .then(manifest => { if (active && manifest) setOfflineModel(manifest) }).catch(() => {})
    }
    return () => {
      active = false
      cameraRequest.current += 1
      stopTracks(stream.current)
      stream.current = null
    }
  }, [])

  useEffect(() => {
    if (!photo) return
    const url = URL.createObjectURL(photo)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [photo])

  useEffect(() => {
    if (!photo || !preview || !canvas.current) return
    let active = true
    const img = new Image()
    img.onload = () => {
      if (!active || !canvas.current) return
      drawEditedImage(canvas.current, img, rotation, crop)
      setReady(true)
    }
    img.onerror = () => {
      if (active) setError('scan_bad_file')
    }
    img.src = preview
    return () => { active = false }
  }, [photo, preview, rotation, crop])

  async function openCamera(direction = 'environment') {
    closeCamera()
    setError('')
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setError('scan_camera_fallback')
      return
    }
    const request = cameraRequest.current
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        audio: false, video: { facingMode: { ideal: direction }, width: { ideal: 1600 } },
      })
      if (request !== cameraRequest.current || !video.current) {
        stopTracks(media)
        return
      }
      stream.current = media
      facing.current = direction
      video.current.srcObject = media
      setStreaming(true)
      await video.current.play()
      const devices = await navigator.mediaDevices.enumerateDevices()
      if (request === cameraRequest.current) setSwitchable(devices.filter(item => item.kind === 'videoinput').length > 1)
    } catch {
      if (request === cameraRequest.current) {
        closeCamera()
        setError('scan_camera_denied')
      }
    }
  }

  function choosePhoto(file) {
    if (!file) return
    if (!allowedTypes.includes(file.type) || file.size > 20 * 1024 * 1024) {
      setError('scan_bad_file')
      return
    }
    closeCamera()
    setError('')
    setResult(null)
    setSubmitted(null)
    setSaveStatus('')
    setPreview('')
    setReady(false)
    setRotation(0)
    setCrop(100)
    setPhoto(file)
  }

  async function capture() {
    const frame = video.current
    if (!frame?.videoWidth) return
    const shot = document.createElement('canvas')
    const scale = Math.min(1, 1440 / Math.max(frame.videoWidth, frame.videoHeight))
    shot.width = Math.round(frame.videoWidth * scale)
    shot.height = Math.round(frame.videoHeight * scale)
    shot.getContext('2d').drawImage(frame, 0, 0, shot.width, shot.height)
    try {
      choosePhoto(await jpeg(shot))
    } catch {
      setError('scan_bad_file')
    }
  }

  async function analyze(task) {
    setBusy(true)
    setError('')
    try {
      const file = await jpeg(canvas.current)
      setSaveStatus('')
      setSubmitted({ file, task, requests: new Map() })
      setResult({ ...await analyzeLeaf(file, task), inference_location: 'server' })
      setOpen(true)
    } catch {
      setError('scan_network_error')
    } finally {
      setBusy(false)
    }
  }

  async function downloadOfflineModel() {
    setOfflineStatus('scan_offline_downloading')
    try {
      const { installCropModel } = await import('../services/offlineCrop')
      setOfflineModel(await installCropModel())
      setOfflineStatus('scan_offline_ready')
    } catch {
      setOfflineStatus('scan_offline_download_error')
    }
  }

  async function identifyOnDevice() {
    if (!canvas.current || !offlineModel) return
    setBusy(true)
    setError('')
    try {
      const { identifyOffline } = await import('../services/offlineCrop')
      setResult(await identifyOffline(canvas.current, offlineModel))
      setSubmitted({ task: 'offline' })
      setOpen(true)
    } catch {
      setError('scan_offline_run_error')
    } finally {
      setBusy(false)
    }
  }

  async function queuePhoto() {
    if (!canvas.current || syncing) return
    try {
      const file = await jpeg(canvas.current)
      await writeScanQueue({ id: self.crypto.randomUUID(), task: 'disease', bytes: await file.arrayBuffer() })
      setQueueRevision(value => value + 1)
      setQueueError('')
    } catch {
      setQueueError('scan_queue_error')
    }
  }

  async function saveObservation() {
    const field = fields.find(item => item.field_id === fieldId)
    if (!field || !submitted) return
    setSaveStatus('scan_saving')
    try {
      if (!submitted.requests.has(fieldId)) submitted.requests.set(fieldId, self.crypto.randomUUID())
      await saveCropScan(submitted.file, field, submitted.requests.get(fieldId))
      setSaveStatus('scan_saved')
    } catch {
      setSaveStatus('scan_save_error')
    }
  }

  const percent = new Intl.NumberFormat(language, { style: 'percent', maximumFractionDigits: 1 })
  const supported = [...new Set(models?.flatMap(item => item.crops || []) || [])]
  return (
    <section className="agrin-v3-panel space-y-5">
      <div>
        <h2 className="text-2xl font-extrabold">{t('scan_title')}</h2>
        <p className="mt-1 text-sm opacity-80">{t('scan_prompt')}</p>
      </div>
      <div className="relative grid min-h-60 place-items-center overflow-hidden rounded-lg bg-[#1d3024] text-white"
        onDragOver={event => event.preventDefault()}
        onDrop={event => { event.preventDefault(); if (!busy) choosePhoto(event.dataTransfer.files[0]) }}>
        <video ref={video} hidden={!streaming} muted playsInline className="max-h-[52dvh] w-full object-contain" />
        {streaming && <div className="agrin-viewfinder" aria-hidden="true" />}
        {photo && <canvas ref={canvas} className="max-h-[52dvh] max-w-full object-contain" aria-label={t('scan_preview')} />}
        {!streaming && !photo && <div className="flex flex-col items-center gap-3 p-8 text-center text-sm"><ImagePlus size={28} />{t('scan_drop')}</div>}
      </div>
      <div className="flex flex-wrap gap-2">
        {!photo && !streaming && <button className="btn-agrin-dark" onClick={() => openCamera()}><Camera size={16} />{t('scan_camera')}</button>}
        {streaming && <>
          <button className="btn-agrin-dark" onClick={capture}>{t('scan_capture')}</button>
          {switchable && <button className="btn-agrin-outline" onClick={() => openCamera(facing.current === 'environment' ? 'user' : 'environment')}><SwitchCamera size={16} />{t('scan_switch')}</button>}
          <button className="btn-agrin-outline" onClick={closeCamera}>{t('v3_close')}</button>
        </>}
        <label className="btn-agrin-outline relative overflow-hidden focus-within:outline-2">
          {t('scan_gallery')}
          <input className="absolute inset-0 cursor-pointer opacity-0" type="file" accept={allowedTypes.join(',')} disabled={busy} onChange={event => { choosePhoto(event.target.files[0]); event.target.value = '' }} />
        </label>
        {!streaming && !photo && <label className="btn-agrin-outline relative overflow-hidden focus-within:outline-2">
          {t('scan_native')}
          <input className="absolute inset-0 cursor-pointer opacity-0" type="file" accept="image/*" capture="environment" onChange={event => { choosePhoto(event.target.files[0]); event.target.value = '' }} />
        </label>}
        {photo && <button className="btn-agrin-outline" disabled={busy} onClick={() => { setPhoto(null); setPreview(''); setReady(false); setResult(null); setError('') }}>{t('scan_retake')}</button>}
      </div>
      {photo && ready && <div className="flex flex-wrap items-center gap-3">
        <button className="btn-agrin-outline" disabled={busy} onClick={() => setRotation(value => (value + 90) % 360)}><RotateCw size={16} />{t('scan_rotate')}</button>
        <label className="flex flex-wrap items-center gap-2 text-sm">{t('scan_crop')} <input type="range" min="50" max="100" value={crop} disabled={busy} onChange={event => setCrop(Number(event.target.value))} /> {crop}%</label>
      </div>}
      {error && <p role="alert" className="text-sm text-red-700 dark:text-red-300">{t(error)}</p>}
      {photo && <div className="flex flex-wrap gap-2">
        <button className="btn-agrin-cta" disabled={!ready || busy} onClick={() => analyze('disease')}>{busy ? t('scan_working') : t('scan_screen')}</button>
        <button className="btn-agrin-outline" disabled={!ready || busy} onClick={() => analyze('crop')}>{t('scan_identify')}</button>
        <button className="btn-agrin-outline" disabled={!ready || busy || syncing} onClick={queuePhoto}>{t('scan_queue')}</button>
      </div>}
      <p className="text-sm opacity-80">{supported.length ? `${t('scan_supported')} ${supported.join(', ')}` : t('scan_coverage_unavailable')}</p>
      {(offlineModel || models?.some(model => model.task === 'crop' && model.status === 'READY')) && window.isSecureContext && 'caches' in window && (
        <div className="flex flex-wrap items-center gap-3">
          {!offlineModel && <button className="btn-agrin-outline" disabled={offlineStatus === 'scan_offline_downloading'} onClick={downloadOfflineModel}>
            {t(offlineStatus === 'scan_offline_downloading' ? offlineStatus : 'scan_offline_download')}
          </button>}
          {offlineModel && <button className="btn-agrin-outline" disabled={!photo || !ready || busy} onClick={identifyOnDevice}>{t('scan_offline_identify')}</button>}
          {offlineStatus && offlineStatus !== 'scan_offline_downloading' && <p role="status" className="text-sm">{t(offlineStatus)}</p>}
        </div>
      )}
      {queueError && <p role="alert" className="text-sm">{t(queueError)}</p>}
      {queue.length > 0 && <section className="space-y-2 border-t border-current/20 pt-4">
        <h3 className="font-bold">{t('scan_queue_title')}</h3>
        {queue.map(entry => <div className="flex items-center gap-3 text-sm" key={entry.id}>
          {entry.result ? <button className="underline" onClick={() => { setSubmitted(null); setResult({ ...entry.result, inference_location: 'server' }); setSaveStatus(''); setOpen(true) }}>{t('scan_result')}</button> : <span>{t('scan_queue_waiting')}</span>}
          <button className="underline" disabled={syncing} onClick={async () => { await removeQueuedScan(entry.id); setQueue(await readScanQueue()) }}>{t('scan_queue_remove')}</button>
        </div>)}
      </section>}
      {result && <button className="btn-agrin-outline" onClick={() => setOpen(true)}>{t('scan_result')}</button>}
      <Sheet open={open} onOpenChange={setOpen}>
        {result && <SheetContent closeLabel={t('v3_close')}>
          <SheetTitle className="pr-10 text-xl font-bold">{t('scan_result')}</SheetTitle>
          <SheetDescription className="mb-4 text-sm opacity-80">{t('scan_status_' + result.status)}</SheetDescription>
          {result.inference_location && <p className="mb-2 text-sm font-semibold">
            {t(result.inference_location === 'device' ? 'scan_location_device' : 'scan_location_server')}
            {result.runtimeMs != null && <span className="ml-2 opacity-80">{Math.round(result.runtimeMs)} ms</span>}
          </p>}
          {result.status === 'ASSESSED' && <div className="space-y-3 text-sm">
            <p><strong className="capitalize">{result.crop}</strong> {result.scientific_name && <em>({result.scientific_name})</em>}</p>
            {result.condition && <p className="capitalize">{result.condition}</p>}
            <p title={t('scan_confidence_tip')}>{t('scan_confidence')} {percent.format(result.confidence)}</p>
            {result.model_version && <p>{t('scan_model')} {result.model_version}</p>}
            {result.top_predictions?.length > 0 && <ol className="list-decimal space-y-1 pl-5">
              {result.top_predictions.map(item => <li key={item.crop + item.condition} className="capitalize">{item.crop} {item.condition && `· ${item.condition}`} · {percent.format(item.confidence)}</li>)}
            </ol>}
            <p>{t('scan_field_limit')}</p>
            {result.condition && submitted?.task === 'disease' && <div className="space-y-2 border-t border-current/20 pt-3">
              {fields.length ? <>
                <label className="grid gap-1">{t('scan_select_field')}
                  <select className="farm-input" value={fieldId} onChange={event => { setFieldId(event.target.value); setSaveStatus('') }}>
                    <option value="">—</option>
                    {fields.map(field => <option key={field.field_id} value={field.field_id}>{field.name}</option>)}
                  </select>
                </label>
                <button className="btn-agrin-dark" onClick={saveObservation} disabled={!fieldId || ['scan_saving', 'scan_saved'].includes(saveStatus)}>{t('scan_save')}</button>
                {saveStatus && <p role="status">{t(saveStatus)}</p>}
              </> : <Link to="/fields" className="underline">{t('scan_create_field')}</Link>}
            </div>}
            {result.condition && <details>
              <summary className="cursor-pointer font-semibold">{t('scan_guidance')}</summary>
              {result.agronomic_advisory?.reference && <div className="my-2 space-y-2">
                <p>{t('scan_ref_symptoms_' + result.agronomic_advisory.reference.key)}</p>
                <p>{t('scan_ref_management_' + result.agronomic_advisory.reference.key)}</p>
                <a className="underline" href={result.agronomic_advisory.reference.source} target="_blank" rel="noreferrer">{t('scan_reference')}</a>
              </div>}
              <p className="my-2">{t('scan_extension')}</p>
              <a className="underline" href="https://kvk.icar.gov.in/" target="_blank" rel="noreferrer">{t('scan_kvk')}</a>
            </details>}
          </div>}
          {result.image_quality?.issues?.length > 0 && <ul className="my-2 list-disc pl-5 text-sm">
            {result.image_quality.issues.map(issue => <li key={issue}>{t('scan_quality_' + issue)}</li>)}
          </ul>}
          {preview && submitted && <img className="mt-4 max-h-52 w-full object-contain" src={preview} alt={t('scan_original')} />}
        </SheetContent>}
      </Sheet>
    </section>
  )
}
