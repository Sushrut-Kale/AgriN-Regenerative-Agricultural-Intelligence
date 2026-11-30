import React, { useState, useEffect } from 'react'
import HeaderNav from '../components/HeaderNav'
import { useLanguage } from '../context/LanguageContext'
import { getSatelliteStatus } from '../services/api'
import CropScanner from '../components/CropScanner'
import {
  Satellite, Eye, AlertCircle, CheckCircle2,
  Layers, ShieldCheck, Info, RefreshCw, Camera, Sparkles
} from 'lucide-react'

export default function AgriVision() {
  const { t } = useLanguage()
  const [activeTab, setActiveTab] = useState('satellite') // 'satellite' | 'disease'
  const [selectedSatelliteIndex, setSelectedSatelliteIndex] = useState('NDVI') // NDVI, NDMI, EVI
  const [satStatus, setSatStatus] = useState(null)
  const [loadingSat, setLoadingSat] = useState(true)

  useEffect(() => {
    getSatelliteStatus()
      .then(res => setSatStatus(res))
      .catch(() => setSatStatus({ status: 'NOT_CONNECTED', message: 'Satellite provider status unreachable.' }))
      .finally(() => setLoadingSat(false))
  }, [])

  return (
    <div className="min-h-screen bg-[#F7F7F2] text-[#171814]">
      <HeaderNav />

      {/* Hero Banner */}
      <section className="bg-[#183B2A] text-white py-10 px-4 sm:px-6 lg:px-8 border-b border-[#E5E5DC]/15">
        <div className="max-w-7xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-[#E7D927] text-xs font-semibold mb-3 border border-white/15">
            <Satellite size={14} />
            <span>Copernicus Sentinel-2 & Plant-Level Computer Vision</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
            {t('nav_agrivision', 'AgriVision Remote & Plant Intelligence')}
          </h1>
          <p className="text-[#F7F7F2]/80 text-sm sm:text-base mt-2 max-w-2xl leading-relaxed">
            Multi-spectral satellite field observation combined with leaf-image screening for leaf anomalies.
          </p>

          {/* Mode Tabs */}
          <div className="mt-8 flex items-center gap-3">
            <button
              onClick={() => setActiveTab('satellite')}
              className={`flex items-center gap-2 px-4 py-2 rounded-full text-xs font-bold transition-all cursor-pointer ${activeTab === 'satellite'
                  ? 'bg-[#E7D927] text-[#171814]'
                  : 'bg-white/10 hover:bg-white/20 text-white'
                }`}
            >
              <Satellite size={16} />
              <span>Sentinel-2 Satellite Indices</span>
            </button>
            <button
              onClick={() => setActiveTab('disease')}
              className={`flex items-center gap-2 px-4 py-2 rounded-full text-xs font-bold transition-all cursor-pointer ${activeTab === 'disease'
                  ? 'bg-[#E7D927] text-[#171814]'
                  : 'bg-white/10 hover:bg-white/20 text-white'
                }`}
            >
              <Camera size={16} />
              <span>Leaf Disease Vision Screening</span>
            </button>
          </div>
        </div>
      </section>

      {/* Main Container */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'satellite' ? (
          /* Satellite View */
          <div className="space-y-8">
            {/* Satellite Metadata Bar */}
            <div className="bg-white rounded-2xl p-5 shadow-sm border border-slate-200 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-xl bg-cyan-50 text-cyan-700 flex items-center justify-center font-bold">
                  <Satellite size={22} />
                </div>
                <div>
                  <div className="text-xs font-bold text-slate-800 flex items-center gap-2">
                    <span>Copernicus Sentinel-2 Constellation</span>
                    {loadingSat ? (
                      <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
                        CHECKING…
                      </span>
                    ) : satStatus?.status === 'CONNECTED' ? (
                      <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 border border-emerald-200">
                        CONNECTED
                      </span>
                    ) : (
                      <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded bg-rose-100 text-rose-800 border border-rose-200">
                        NOT_CONNECTED (UNLINKED)
                      </span>
                    )}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-0.5">
                    {satStatus?.status === 'CONNECTED'
                      ? 'GSD: 10m Ground Resolution · Copernicus Data Space linked'
                      : (satStatus?.message || 'No live Sentinel-2 API credentials configured. Live vegetation indices are UNAVAILABLE.')}
                  </div>
                </div>
              </div>

              {/* Index Switcher */}
              <div className="flex items-center gap-2 bg-slate-100 p-1.5 rounded-xl border border-slate-200">
                {[
                  { id: 'NDVI', label: 'NDVI (Vegetation Vigor)' },
                  { id: 'NDMI', label: 'NDMI (Canopy Moisture)' },
                  { id: 'EVI', label: 'EVI (Enhanced Index)' },
                ].map(idx => (
                  <button
                    key={idx.id}
                    onClick={() => setSelectedSatelliteIndex(idx.id)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${selectedSatelliteIndex === idx.id
                        ? 'bg-white text-emerald-800 shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                      }`}
                  >
                    {idx.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Interactive Multi-spectral Map Card */}
            <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6">
                <div>
                  <h2 className="text-lg font-black text-slate-900">
                    Field Multi-spectral Heatmap — {selectedSatelliteIndex}
                  </h2>
                  <p className="text-xs text-slate-500">
                    Target Field: Parbhani Plot 01 (Soybean-Chickpea rotation, 2.4 ha)
                  </p>
                </div>
                <div className="flex items-center gap-2 text-xs font-bold text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200 self-start sm:self-auto">
                  <Sparkles size={14} />
                  <span>Mean Index: 0.68 (Optimal Health)</span>
                </div>
              </div>

              {/* Synthetic/Simulated Sentinel Heatmap Visualizer */}
              <div className="relative rounded-2xl overflow-hidden border border-slate-200 bg-slate-900 aspect-video max-h-[420px] flex items-center justify-center">
                {/* SVG Visual Representation */}
                <svg className="w-full h-full" viewBox="0 0 800 450">
                  <defs>
                    <radialGradient id="fieldHealthGrad" cx="50%" cy="50%" r="65%">
                      <stop offset="0%" stopColor="#22c55e" stopOpacity="0.85" />
                      <stop offset="50%" stopColor="#15803d" stopOpacity="0.75" />
                      <stop offset="80%" stopColor="#ca8a04" stopOpacity="0.65" />
                      <stop offset="100%" stopColor="#1e293b" stopOpacity="0.9" />
                    </radialGradient>
                    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
                    </pattern>
                  </defs>

                  {/* Satellite background texture */}
                  <rect width="100%" height="100%" fill="#0f172a" />
                  <rect width="100%" height="100%" fill="url(#grid)" />

                  {/* Field polygon boundary with gradient fill */}
                  <polygon
                    points="160,80 640,110 680,360 220,380"
                    fill="url(#fieldHealthGrad)"
                    stroke="#4ade80"
                    strokeWidth="3"
                    strokeDasharray="6,4"
                  />

                  {/* Sensor Node markers */}
                  <circle cx="340" cy="200" r="8" fill="#38bdf8" stroke="#ffffff" strokeWidth="2" />
                  <text x="355" y="205" fill="#ffffff" fontSize="12" fontWeight="bold">Node 1 (AgriSense-001)</text>

                  <circle cx="520" cy="270" r="8" fill="#38bdf8" stroke="#ffffff" strokeWidth="2" />
                  <text x="535" y="275" fill="#ffffff" fontSize="12" fontWeight="bold">Node 2 (Virtual Wokwi)</text>

                  {/* Water Stress pocket */}
                  <ellipse cx="600" cy="220" rx="45" ry="30" fill="rgba(239, 68, 68, 0.4)" stroke="#ef4444" strokeWidth="1.5" />
                  <text x="570" y="225" fill="#fca5a5" fontSize="10" fontWeight="bold">Canopy Dry Zone</text>
                </svg>

                {/* HUD Overlay */}
                <div className="absolute top-4 left-4 bg-slate-900/80 backdrop-blur p-3 rounded-xl border border-white/20 text-white text-xs space-y-1">
                    <div className="font-bold flex items-center gap-1.5 text-purple-300">
                      <span className="w-2 h-2 rounded-full bg-purple-400" />
                      <span>{satStatus?.status === 'CONNECTED' ? 'Sentinel-2B Tile' : 'ILLUSTRATIVE SCHEMATIC (SYNTHETIC)'}</span>
                    </div>
                    <div className="text-[11px] text-slate-300">Reference Coordinates: Lat 19.26° N, Lon 76.77° E</div>
                    <div className="text-[11px] text-amber-300">
                      {satStatus?.status === 'CONNECTED' ? 'Live STAC Feed' : 'Provider NOT_CONNECTED — no live imagery claimed'}
                    </div>
                  </div>

                  {/* Color Legend */}
                  <div className="absolute bottom-4 right-4 bg-slate-900/85 backdrop-blur p-3 rounded-xl border border-white/20 text-white text-xs">
                    <div className="font-bold mb-1 text-[11px]">Vegetation Index Scale</div>
                    <div className="flex items-center gap-1">
                      <span className="text-[10px] text-rose-400">0.1 (Bare)</span>
                      <div className="w-32 h-2.5 rounded bg-gradient-to-r from-red-500 via-amber-400 to-emerald-500" />
                      <span className="text-[10px] text-emerald-400">0.9 (Dense)</span>
                    </div>
                  </div>
                </div>

                {/* Explanatory Index Cards */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                    <h4 className="font-bold text-slate-900 mb-1">NDVI (Normalized Difference Vegetation)</h4>
                    <p className="text-slate-600 leading-snug">
                      Calculated as (NIR - Red) / (NIR + Red). Quantifies photosynthetic chlorophyll absorption. Values above 0.6 indicate vigorous vegetative development.
                    </p>
                  </div>
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                    <h4 className="font-bold text-slate-900 mb-1">NDMI (Normalized Difference Moisture)</h4>
                    <p className="text-slate-600 leading-snug">
                      Calculated as (NIR - SWIR) / (NIR + SWIR). Directly correlates with leaf water content and detects incipient drought stress 4 days before visible wilting.
                    </p>
                  </div>
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                    <h4 className="font-bold text-slate-900 mb-1">EVI (Enhanced Vegetation Index)</h4>
                    <p className="text-slate-600 leading-snug">
                      Corrects for atmospheric aerosols and soil background reflections, preventing saturation in dense closed-canopy crops like Sugarcane and Banana.
                    </p>
                  </div>
                </div>
              </div>
            </div>
            ) : (
              <CropScanner />
        )}
            </main>
          </div>
        )
}
