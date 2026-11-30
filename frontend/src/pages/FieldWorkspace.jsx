import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import * as Tabs from '@radix-ui/react-tabs'
import { GeoJSON, MapContainer, TileLayer } from 'react-leaflet'
import { geoJSON } from 'leaflet'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import 'leaflet/dist/leaflet.css'
import HeaderNav from '../components/HeaderNav'
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from '../components/ui/sheet'
import AddYourFieldModal from '../components/AddYourFieldModal'
import { useApp } from '../context/AppContext'
import { useLanguage } from '../context/LanguageContext'
import { addFieldEvent, getFieldWorkspace, getFieldIrrigation } from '../services/api'
import { getSavedFields, rememberField } from '../services/fieldKeys'

const eventKinds = ['observation', 'irrigation', 'rainfall', 'regenerative', 'soil_treatment', 'soil_organic_carbon']
const irrigationInputs = ['crop_coefficient', 'effective_rain_fraction', 'application_efficiency']
const sensors = ['soil_moisture', 'soil_temperature', 'soil_ph', 'soil_ec']

function FieldList() {
  const { t } = useLanguage()
  const { sessionId } = useApp()
  const [fields, setFields] = useState(getSavedFields)
  const [open, setOpen] = useState(false)
  const [farmId] = useState(() => {
    if (sessionId) return sessionId
    const existing = localStorage.getItem('agrin_workspace_farm')
    if (existing) return existing
    const created = crypto.randomUUID()
    localStorage.setItem('agrin_workspace_farm', created)
    return created
  })
  return <>
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-3xl font-extrabold">{t('v3_fields')}</h1>
      <button className="btn-agrin-dark" onClick={() => setOpen(true)}>{t('add_field_modal_title', 'Add your field')}</button>
    </div>
    <section className="agrin-v3-panel space-y-4">
      {fields.length === 0 && <p>{t('field_empty')}</p>}
      <ul className="space-y-3">
        {fields.map(field => <li key={field.field_id}><Link className="inline-block font-semibold underline" to={`/fields/${field.field_id}`}>{field.name}</Link></li>)}
      </ul>
      <Link className="text-sm underline" to="/field-intelligence">{t('nav_field_intelligence', 'Field Intelligence')}</Link>
    </section>
    <AddYourFieldModal isOpen={open} onClose={() => setOpen(false)} onFieldCreated={() => setFields(getSavedFields())} defaultFarmId={farmId} />
  </>
}

function Boundary({ geometry }) {
  if (!geometry) return null
  return <MapContainer bounds={geoJSON(geometry).getBounds()} className="z-0 h-64 rounded-lg" scrollWheelZoom={false}>
    <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' />
    <GeoJSON data={geometry} style={{ color: '#2f643f', weight: 2 }} />
  </MapContainer>
}

function Trends({ telemetry }) {
  const { t, language } = useLanguage()
  const [sensor, setSensor] = useState(sensors[0])
  const [simulation, setSimulation] = useState(false)
  const kind = simulation ? 'simulation' : 'sensor'
  const devices = [...new Set(telemetry.filter(record => record.kind === kind).map(record => record.device_id))]
  const points = [...telemetry].reverse().filter(record => record.kind === kind).flatMap(record => {
    const item = record.measurements.find(row => row.parameter_name === sensor && row.is_valid && Number.isFinite(row.calibrated_value))
    return item ? [{ time: new Date(record.timestamp).toLocaleTimeString(language), [record.device_id]: item.calibrated_value }] : []
  })
  return <div className="space-y-3">
    <div className="flex flex-wrap items-center gap-3">
      <select aria-label={t('v3_sensors')} className="farm-input w-auto" value={sensor} onChange={event => setSensor(event.target.value)}>
        {sensors.map(key => <option key={key} value={key}>{t('sensor_' + key)}</option>)}
      </select>
      <label className="flex gap-2 text-sm"><input type="checkbox" checked={simulation} onChange={event => setSimulation(event.target.checked)} />{t('sensor_synthetic')}</label>
    </div>
    {points.length ? <div className="h-60">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={points}><CartesianGrid vertical={false} opacity={0.35} /><XAxis dataKey="time" tick={{ fontSize: 11 }} /><YAxis width={40} /><Tooltip />
          {devices.map((device, index) => <Line key={device} dataKey={device} name={device.slice(0, 8)} connectNulls isAnimationActive={false} stroke={['#478354', '#a57825', '#5a76a9'][index % 3]} dot />)}
        </LineChart>
      </ResponsiveContainer>
    </div> : <p>{t('field_no_trend')}</p>}
  </div>
}

function Timeline({ workspace, token, refresh }) {
  const { t, language } = useLanguage()
  const [kind, setKind] = useState('observation')
  const [failure, setFailure] = useState(false)
  const [pending, setPending] = useState(false)
  const timeline = [
    ...workspace.events,
    ...workspace.scans.map(scan => ({ id: scan.scan_id, kind: 'scan', timestamp: scan.created_at, notes: [scan.result.crop, scan.result.condition].filter(Boolean).join(' · ') })),
    ...workspace.telemetry.map(record => ({ id: record.device_id + record.timestamp, kind: record.kind, timestamp: record.timestamp, notes: record.measurements.map(reading => `${t('sensor_' + reading.parameter_name, reading.parameter_name)} ${reading.calibrated_value ?? '—'} ${reading.unit ?? ''}`).join(' · ') })),
  ].sort((left, right) => Date.parse(right.timestamp) - Date.parse(left.timestamp))

  async function submit(event) {
    event.preventDefault()
    setPending(true)
    setFailure(false)
    const form = event.currentTarget
    const data = new FormData(form)
    try {
      await addFieldEvent(workspace.field.field_id, token, {
        kind, notes: data.get('notes') || null,
        amount: data.get('amount') ? Number(data.get('amount')) : null,
      })
      form.reset()
      refresh()
    } catch {
      setFailure(true)
    } finally {
      setPending(false)
    }
  }

  const carbon = workspace.events.filter(event => event.kind === 'soil_organic_carbon')
  return <>
    <form className="mb-5 grid gap-3 border-b border-current/20 pb-5" onSubmit={submit}>
      <label className="grid gap-1 text-sm">{t('field_event')}
        <select className="farm-input" value={kind} onChange={event => setKind(event.target.value)}>
          {eventKinds.map(item => <option key={item} value={item}>{t('field_event_' + item)}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm">{t('field_notes')}<textarea name="notes" className="farm-input" maxLength={2000} rows={2} /></label>
      {['irrigation', 'rainfall', 'soil_organic_carbon'].includes(kind) && <label className="grid gap-1 text-sm">
        {t(kind === 'soil_organic_carbon' ? 'field_carbon_amount' : 'field_water_amount')}
        <input key={kind} className="farm-input" name="amount" type="number" step="any" min="0" required />
      </label>}
      <button className="btn-agrin-dark justify-self-start" disabled={pending}>{t('field_log')}</button>
      {failure && <p role="alert">{t('field_error')}</p>}
    </form>
    {carbon.length > 1 && <p className="mb-4 text-sm">{t('field_carbon_comparison')} {carbon.at(-1).amount}% → {carbon[0].amount}%</p>}
    {timeline.length ? <ol className="divide-y divide-current/15">
      {timeline.map((item, index) => <li className="space-y-1 py-3 text-sm" key={item.id + index}>
        <strong>{t('field_event_' + item.kind)}</strong> · <time dateTime={item.timestamp}>{new Date(item.timestamp).toLocaleString(language)}</time>
        {item.notes && <p>{item.notes}</p>}
        {item.amount != null && <p>{item.amount}{item.kind === 'soil_organic_carbon' ? '%' : ' mm'}</p>}
      </li>)}
    </ol> : <p>{t('field_no_timeline')}</p>}
  </>
}

function Irrigation({ field, token }) {
  const { t } = useLanguage()
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  async function calculate(event) {
    event.preventDefault()
    setBusy(true)
    setError(false)
    const data = new FormData(event.currentTarget)
    try {
      setResult(await getFieldIrrigation(field.field_id, token, Object.fromEntries(irrigationInputs.map(key => [key, data.get(key) === '' ? null : Number(data.get(key))]))))
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }
  return <div className="space-y-4">
    <form className="grid gap-3 md:grid-cols-3" onSubmit={calculate}>
      {irrigationInputs.map((key, index) => <label key={key} className="grid gap-1 text-sm">{t('field_' + key)}
        <input className="farm-input" name={key} type="number" step="any" min={index === 1 ? 0 : 0.01} max={index === 0 ? 2 : 1} />
      </label>)}
      <button className="btn-agrin-dark justify-self-start" disabled={busy}>{t('field_calculate')}</button>
    </form>
    {error && <p role="alert">{t('field_error')}</p>}
    {result && <div role="status" className="space-y-2 text-sm">
      <p className="font-bold">{t('field_irrigation_' + result.status)}</p>
      {result.missing.length > 0 && <p>{t('field_missing')} {result.missing.map(key => t('field_' + key, key)).join(', ')}</p>}
      {result.forecast_dates && <p>{result.forecast_dates.join(' – ')} · ET₀ {result.inputs.et0_mm} mm · {t('field_event_rainfall')} {result.inputs.forecast_rainfall_mm} mm</p>}
      {result.gross_application_mm != null && <p>ETc {result.crop_evapotranspiration_mm} mm · {t('field_water_amount')} {result.gross_application_mm} mm · {result.water_volume_liters} L</p>}
      {result.assumptions && <p>{t('field_irrigation_assumptions')}</p>}
      <p className="flex gap-4">{result.sources.map((url, index) => <a key={url} className="underline" href={url} target="_blank" rel="noreferrer">{index === 0 ? 'FAO-56' : 'Open-Meteo'}</a>)}</p>
    </div>}
  </div>
}

function Evidence({ workspace }) {
  const { t, language } = useLanguage()
  const { soil_timestamp: soil, latest_crop_scan: scan, soil_organic_carbon: carbon, latest_irrigation: irrigation } = workspace.evidence
  return <div className="space-y-4">
    <dl className="grid gap-3 text-sm sm:grid-cols-3">
      <div><dt className="font-semibold">{t('field_event_sensor')}</dt><dd>{soil ? new Date(soil).toLocaleString(language) : '—'}</dd></div>
      <div><dt className="font-semibold">{t('field_event_scan')}</dt><dd>{scan ? [scan.result.crop, scan.result.condition].filter(Boolean).join(' · ') : '—'}</dd></div>
      <div><dt className="font-semibold">{t('field_carbon_amount')}</dt><dd>{carbon ? carbon.amount + '%' : '—'}</dd></div>
    </dl>
    {irrigation && <p className="text-sm"><strong>{t('field_tab_water')}</strong> · {t('field_irrigation_' + irrigation.status)} · {new Date(irrigation.timestamp).toLocaleString(language)}</p>}
    <h2 className="font-bold">{t('field_event_regenerative')}</h2>
    {workspace.regenerative.length === 0 && <p className="text-sm">{t('field_missing')}</p>}
    {workspace.regenerative.map((entry, index) => <details key={entry.title + index} className="border-t border-current/15 pt-2 text-sm">
      <summary className="cursor-pointer font-semibold">{entry.title}</summary>
      <p className="mt-1">{entry.rationale}</p>
      {entry.limitations?.length > 0 && <p className="mt-1 opacity-80">{entry.limitations.join(' ')}</p>}
    </details>)}
  </div>
}

function FieldDetail({ fieldId }) {
  const { t } = useLanguage()
  const [key, setKey] = useState(() => getSavedFields().find(field => field.field_id === fieldId)?.field_token || '')
  const [access, setAccess] = useState(key)
  const [workspace, setWorkspace] = useState(null)
  const [error, setError] = useState(false)
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    if (!access) return
    let alive = true
    setError(false)
    getFieldWorkspace(fieldId, access).then(payload => {
      if (!alive) return
      setWorkspace(payload)
      rememberField({ ...payload.field, field_token: access })
    }).catch(() => { if (alive) setError(true) })
    return () => { alive = false }
  }, [fieldId, access, revision])
  return <>
    <Link className="text-sm font-semibold underline" to="/fields">{t('v3_fields')}</Link>
    {!workspace && <form className="agrin-v3-panel flex flex-wrap items-end gap-3" onSubmit={event => {
      event.preventDefault()
      setAccess(key.trim())
      setRevision(value => value + 1)
    }}>
      <label className="grid gap-1 text-sm">{t('field_access')}<input className="farm-input" type="password" required value={key} onChange={event => setKey(event.target.value)} /></label>
      <button className="btn-agrin-dark">{t('sensor_connect')}</button>
      {error && <p role="alert">{t('field_error')}</p>}
      {access && !error && <p role="status">{t('field_loading')}</p>}
    </form>}
    {workspace && <>
      <header className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-3xl font-extrabold">{workspace.field.name}</h1>
          <Sheet>
            <SheetTrigger className="btn-agrin-outline">{t('field_config')}</SheetTrigger>
            <SheetContent closeLabel={t('v3_close')}>
              <SheetTitle className="text-lg font-bold">{t('field_config')}</SheetTitle>
              <SheetDescription className="my-2 text-sm">{t('field_key_help')}</SheetDescription>
              <label className="my-3 grid gap-1 text-sm">{t('field_access')}
                <input className="farm-input font-mono" value={access} readOnly onFocus={event => event.target.select()} />
              </label>
              <Link className="btn-agrin-dark" to={`/devices/register?field=${fieldId}`}>{t('sensor_register')}</Link>
            </SheetContent>
          </Sheet>
        </div>
        <p className="text-sm opacity-80">{[workspace.field.current_crop, workspace.field.growth_stage, workspace.field.soil_type, workspace.field.area_hectares && `${workspace.field.area_hectares} ha`].filter(Boolean).join(' · ')}</p>
      </header>
      <Boundary geometry={workspace.field.boundary_geojson} />
      <Tabs.Root defaultValue="overview" className="agrin-v3-panel">
        <Tabs.List className="mb-4 flex flex-wrap gap-3 border-b border-current/20">
          {['overview', 'timeline', 'soil', 'water'].map(key => <Tabs.Trigger key={key} value={key} className="border-b-2 border-transparent px-2 py-2 font-semibold data-[state=active]:border-[#50835b]">{t('field_tab_' + key)}</Tabs.Trigger>)}
        </Tabs.List>
        <Tabs.Content value="overview"><Evidence workspace={workspace} /></Tabs.Content>
        <Tabs.Content value="timeline"><Timeline workspace={workspace} token={access} refresh={() => setRevision(value => value + 1)} /></Tabs.Content>
        <Tabs.Content value="soil"><Trends telemetry={workspace.telemetry} />
          <p className="mt-4 text-sm">{t('sensor_devices')} · {workspace.devices.map(device => device.name).join(', ') || '—'}</p>
        </Tabs.Content>
        <Tabs.Content value="water"><Irrigation field={workspace.field} token={access} /></Tabs.Content>
      </Tabs.Root>
    </>}
  </>
}

export default function FieldWorkspace() {
  const { fieldId } = useParams()
  return <div className="agrin-v3-page min-h-screen">
    <HeaderNav />
    <main className="mx-auto max-w-5xl space-y-5 px-4 py-7 sm:px-6">
      {fieldId ? <FieldDetail key={fieldId} fieldId={fieldId} /> : <FieldList />}
    </main>
  </div>
}
