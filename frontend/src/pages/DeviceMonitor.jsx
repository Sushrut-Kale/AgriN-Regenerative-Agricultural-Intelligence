import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import * as Tabs from '@radix-ui/react-tabs'
import { ExternalLink } from 'lucide-react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import HeaderNav from '../components/HeaderNav'
import { useLanguage } from '../context/LanguageContext'
import { getDeviceStatus, getLatestTelemetry, getTelemetryHistory, streamTelemetry, telemetryIngestURL } from '../services/api'

const defaults = {
  soil_moisture: { minimum: 0, maximum: 100, step: 1, unit: '%' },
  soil_temperature: { minimum: -10, maximum: 60, step: 1, unit: '°C' },
  soil_ph: { minimum: 3, maximum: 10, step: 0.1, unit: 'pH' },
  soil_ec: { minimum: 0, maximum: 20, step: 0.1, unit: 'dS/m' },
}
const expected = [...Object.keys(defaults), 'nitrogen', 'phosphorus', 'potassium']
const scenarios = {
  normal: [42, 28, 6.8, 1.2],
  drought: [14, 36, 6.8, 1.5],
  wet: [85, 24, 6.6, 1.0],
  acidic: [40, 29, 4.4, 1.2],
  alkaline: [40, 28, 9.3, 1.2],
  saline: [40, 30, 7.7, 9],
}
const canonical = { SOIL_MOISTURE: 'soil_moisture', SOIL_TEMP: 'soil_temperature', SOIL_PH: 'soil_ph', SOIL_EC: 'soil_ec', NITROGEN: 'nitrogen', PHOSPHORUS: 'phosphorus', POTASSIUM: 'potassium' }
const wokwiURL = 'https://wokwi.com/projects/481600761380704257'
const usable = row => row.is_valid !== false && Number.isFinite(row.calibrated_value)
const nameOf = row => canonical[row.sensor_type] || row.parameter_name

function savedDevices() {
  try {
    return JSON.parse(localStorage.getItem('agrin_registered_devices') || '[]')
  } catch {
    return []
  }
}

function TelemetryChart({ points, label }) {
  return (
    <div className="h-64" aria-label={label}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={points} margin={{ top: 10, right: 22, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="2 4" opacity={0.4} vertical={false} />
          <XAxis dataKey="time" tick={{ fontSize: 11 }} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
          <Tooltip />
          <Line dataKey="value" name={label} stroke="#50835b" strokeWidth={2} dot={points.length < 3} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

function ScenarioPreview() {
  const { t } = useLanguage()
  const [values, setValues] = useState(scenarios.normal)
  const checks = [[values[0] < 20, 'dry'], [values[0] > 75, 'wet'], [values[2] < 5.5, 'acidic'], [values[2] > 8.5, 'alkaline'], [values[3] > 4, 'salt']]
  const messages = checks.filter(([active]) => active).map(([, kind]) => kind)
  if (!messages.length) messages.push('normal')
  return <section className="agrin-v3-panel space-y-4">
    <h2 className="text-xl font-bold">{t('sensor_synthetic')}</h2>
    <p className="text-sm">{t('sensor_preview_note')}</p>
    <div className="flex flex-wrap gap-2">
      {Object.entries(scenarios).map(([scenario, data]) => <button className="btn-agrin-outline" key={scenario} onClick={() => setValues(data)}>{t('sensor_' + scenario)}</button>)}
    </div>
    <div className="grid gap-3 sm:grid-cols-2">
      {Object.entries(defaults).map(([key, range], index) => <label key={key} className="flex flex-col gap-2 border border-current/20 p-3 text-sm font-semibold">
        {t('sensor_' + key)} <span className="font-mono">{values[index]} {range.unit}</span>
        <input type="range" min={range.minimum} max={range.maximum} step={range.step} value={values[index]} onChange={event => {
          const edited = Number(event.target.value)
          setValues(state => state.map((value, i) => i === index ? edited : value))
        }} />
      </label>)}
    </div>
    <ul aria-live="polite" className="text-sm">{messages.map(kind => <li key={kind}>{t('sensor_' + kind + '_message')}</li>)}</ul>
  </section>
}

export default function DeviceMonitor() {
  const { t, language } = useLanguage()
  const [devices] = useState(savedDevices)
  const [deviceId, setDeviceId] = useState(devices[0]?.device_id || '')
  const [token, setToken] = useState(() => sessionStorage.getItem(`agrin_device_token:${devices[0]?.device_id}`) || '')
  const [connection, setConnection] = useState(() => deviceId && token ? { id: deviceId, token } : null)
  const [tab, setTab] = useState('live')
  const [snapshot, setSnapshot] = useState(null)
  const [latest, setLatest] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState(false)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    if (!connection || tab !== 'live') return
    const { id, token: access } = connection
    const controller = new AbortController()
    const { signal } = controller
    let activePoll = false
    const refresh = async () => {
      if (signal.aborted || activePoll) return
      activePoll = true
      try {
        const [status, current, previous] = await Promise.all([
          getDeviceStatus(id, access), getLatestTelemetry(id, access), getTelemetryHistory(id, 1, 32, access),
        ])
        if (signal.aborted) return
        setSnapshot(status)
        setLatest(value => !value?.timestamp || Date.parse(current.timestamp) >= Date.parse(value.timestamp) ? current : value)
        setHistory(previous.records)
        setError(false)
      } catch {
        if (!signal.aborted) setError(true)
      } finally {
        activePoll = false
      }
    }
    let reconnect
    const subscribe = async () => {
      await streamTelemetry(id, access, signal, event => {
        if (signal.aborted) return
        setLatest(event)
        void refresh()
      }).catch(() => {})
      if (!signal.aborted) reconnect = setTimeout(subscribe, 10000)
    }
    void refresh()
    void subscribe()
    const poll = setInterval(refresh, 15000)
    return () => {
      controller.abort()
      clearInterval(poll)
      clearTimeout(reconnect)
    }
  }, [connection, tab])

  function connect(event) {
    event.preventDefault()
    sessionStorage.setItem(`agrin_device_token:${deviceId.trim()}`, token.trim())
    setSnapshot(null)
    setLatest(null)
    setHistory([])
    setError(false)
    setConnection({ id: deviceId.trim(), token: token.trim() })
  }

  const simulated = snapshot?.hardware_profile?.toLowerCase().includes('wokwi')
  const readings = (latest?.measurements || []).filter(row => simulated ? row.data_source === 'SYNTHETIC' : row.data_source !== 'SYNTHETIC')
  const filteredHistory = history.map(record => ({
    ...record,
    measurements: record.measurements?.filter(row => simulated ? row.data_source === 'SYNTHETIC' : row.data_source !== 'SYNTHETIC') || [],
  }))
  function downloadCSV() {
    const protect = value => {
      let text = value == null ? '' : String(value)
      if (typeof value === 'string' && /^[\s]*[=+@-]/.test(text)) text = "'" + text
      return '"' + text.replaceAll('"', '""') + '"'
    }
    const rows = [
      ['timestamp', 'parameter', 'value', 'unit', 'source', 'quality'],
      ...filteredHistory.flatMap(record => record.measurements.map(row => [
        record.timestamp, nameOf(row), row.calibrated_value, row.unit, row.data_source, row.quality,
      ])),
    ]
    const blob = new Blob([rows.map(row => row.map(protect).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'agrisense-telemetry.csv'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  const active = readings.filter(usable)
  const missing = expected.filter(key => !active.some(row => nameOf(row) === key))
  const date = value => value ? new Date(value).toLocaleString(language) : '—'
  const points = [...history].reverse().flatMap(record => {
    const reading = record.measurements?.find(row => nameOf(row) === 'soil_moisture'
      && usable(row) && (simulated ? row.data_source === 'SYNTHETIC' : row.data_source === 'SENSOR_MEASURED'))
    return reading ? [{ time: new Date(record.timestamp).toLocaleTimeString(language), value: reading.calibrated_value }] : []
  })

  return <div className="agrin-v3-page min-h-screen">
    <HeaderNav />
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-7 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-extrabold">{t('sensor_title')}</h1>
        <div className="flex flex-wrap gap-2">
          <Link className="btn-agrin-outline" to="/devices/register">{t('sensor_register')}</Link>
          <Link className="btn-agrin-outline" to="/devices/register?profile=wokwi">{t('sensor_register_sim')}</Link>
          <a className="btn-agrin-outline" href={wokwiURL} target="_blank" rel="noreferrer">{t('sensor_wokwi')} <ExternalLink size={14} /></a>
        </div>
      </header>
      <Tabs.Root value={tab} onValueChange={setTab}>
        <Tabs.List className="mb-4 flex gap-2 border-b border-current/20">
          <Tabs.Trigger value="live" className="border-b-2 border-transparent px-3 py-2 font-semibold data-[state=active]:border-[#50835b]">{t('sensor_devices')}</Tabs.Trigger>
          <Tabs.Trigger value="preview" className="border-b-2 border-transparent px-3 py-2 font-semibold data-[state=active]:border-[#50835b]">{t('sensor_preview')}</Tabs.Trigger>
        </Tabs.List>
        <Tabs.Content value="preview"><ScenarioPreview /></Tabs.Content>
        <Tabs.Content value="live" className="space-y-4">
          <form onSubmit={connect} className="agrin-v3-panel flex flex-wrap items-end gap-3">
            {devices.length > 0 && <select className="farm-input w-auto" aria-label={t('sensor_devices')} value={devices.some(device => device.device_id === deviceId) ? deviceId : ''} onChange={event => {
              setDeviceId(event.target.value)
              setToken(sessionStorage.getItem(`agrin_device_token:${event.target.value}`) || '')
            }}>
              <option value="">{t('sensor_devices')}</option>
              {devices.map(device => <option value={device.device_id} key={device.device_id}>{device.name}</option>)}
            </select>}
            <label className="grid flex-1 gap-1 text-sm">{t('sensor_id')}<input className="farm-input" value={deviceId} onChange={event => { setDeviceId(event.target.value); setToken('') }} required /></label>
            <label className="grid flex-1 gap-1 text-sm">{t('sensor_key')}<input className="farm-input" type="password" value={token} onChange={event => setToken(event.target.value)} autoComplete="off" required /></label>
            <button className="btn-agrin-dark" type="submit">{t('sensor_connect')}</button>
            {connection && <button className="btn-agrin-outline" type="button" onClick={() => {
              setConnection(null)
              setSnapshot(null)
              setLatest(null)
              setHistory([])
              setError(false)
            }}>{t('sensor_disconnect')}</button>}
          </form>
          <details className="agrin-v3-panel text-sm">
            <summary className="cursor-pointer font-semibold">{t('sensor_help')}</summary>
            <p className="my-2">{t('sensor_help_note')}</p>
            <label className="grid gap-1">{t('sensor_endpoint')}<input className="farm-input font-mono" value={telemetryIngestURL()} readOnly /></label>
            <button className="mt-2 underline" onClick={async () => {
              try {
                await navigator.clipboard.writeText(telemetryIngestURL())
                setCopied(true)
              } catch {
                setCopied(false)
              }
            }}>{copied ? t('sensor_copied') : t('sensor_copy')}</button>
          </details>
          <p role="status" className="text-sm">{error ? t('sensor_error') : !connection ? t('sensor_empty') : !latest?.telemetry_id ? t('sensor_waiting') : ''}</p>
          {snapshot && <section className="agrin-v3-panel space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-xl font-bold">{snapshot.name}</h2><span className="text-sm font-semibold">{snapshot.status}</span>
              {simulated && <span className="text-sm font-semibold text-purple-800 dark:text-purple-300">{t('sensor_synthetic')}</span>}
            </div>
            <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
              {[
                ['sensor_heartbeat', date(snapshot.last_heartbeat_at)], ['sensor_received', date(latest?.timestamp)],
                ['sensor_signal', snapshot.signal_rssi == null ? '—' : snapshot.signal_rssi + ' dBm'],
                ['sensor_active', active.length],
              ].map(([label, value]) => <div key={label}><dt className="opacity-75">{t(label)}</dt><dd className="font-semibold">{value}</dd></div>)}
            </dl>
            {readings.length > 0 && <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {readings.map((row, index) => <div key={row.sensor_type + index} className="space-y-1 border border-current/20 p-3">
                <p className="text-sm">{t('sensor_' + nameOf(row), row.parameter_name)}</p>
                <p className="text-xl font-bold">{usable(row) ? new Intl.NumberFormat(language, { maximumFractionDigits: 2 }).format(row.calibrated_value) : '—'} <small>{row.unit}</small></p>
                <p className="text-xs opacity-75">{row.data_source} · {row.quality}</p>
              </div>)}
            </div>}
            {missing.length > 0 && <p className="text-sm">{t('sensor_missing')} · {missing.map(key => t('sensor_' + key)).join(', ')}</p>}
          </section>}
          {points.length > 0 && <section className="agrin-v3-panel">
            <h2 className="text-lg font-bold">{t('sensor_history')}</h2>
            <TelemetryChart points={points} label={t('sensor_soil_moisture')} />
          </section>}
          {filteredHistory.length > 0 && <section className="agrin-v3-panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold">{t('sensor_event_log')}</h2>
              <button className="btn-agrin-outline" onClick={downloadCSV}>{t('sensor_download')}</button>
            </div>
            <ol className="divide-y divide-current/15">
              {filteredHistory.slice(0, 8).map(record => <li key={record.telemetry_id} className="py-2 text-sm">
                <time dateTime={record.timestamp} className="font-semibold">{date(record.timestamp)}</time>
                <span className="ml-2 opacity-80">{record.measurements.filter(usable).map(row => t('sensor_' + nameOf(row), nameOf(row))).join(' · ') || '—'}</span>
              </li>)}
            </ol>
          </section>}
        </Tabs.Content>
      </Tabs.Root>
    </main>
  </div>
}
