import { useEffect } from 'react'
import CropScanner from '../components/CropScanner'
import HeaderNav from '../components/HeaderNav'

export default function AgriScan() {
  useEffect(() => {
    if (import.meta.env.PROD && window.isSecureContext && 'serviceWorker' in navigator) {
      navigator.serviceWorker.register('/agrin-sw.js').catch(() => {})
    }
  }, [])
  return (
    <div className="agrin-v3-page min-h-screen">
      <HeaderNav />
      <main className="mx-auto max-w-3xl px-4 py-7 sm:px-6">
        <CropScanner />
      </main>
    </div>
  )
}
