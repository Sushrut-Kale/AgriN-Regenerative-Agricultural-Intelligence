import { useState } from 'react'
import { NavLink } from 'react-router-dom'
import { House, Map, ScanLine, Radio, Ellipsis } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext'
import LanguageSelector from './LanguageSelector'
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from './ui/sheet'

const destinations = [
  ['/', 'v3_home', House],
  ['/fields', 'v3_fields', Map],
  ['/crop-scanner', 'v3_scan', ScanLine],
  ['/devices', 'v3_sensors', Radio],
]
const more = [
  ['/field-intelligence', 'nav_field_intelligence', 'Field Intelligence'],
  ['/farm-details', 'nav_soil_analysis', 'Soil Analysis'],
  ['/crop-explorer', 'nav_crop_explorer', 'Crop Explorer'],
  ['/dashboard', 'nav_my_reports', 'My Reports'],
  ['/agrivision', 'nav_agrivision', 'AgriVision'],
]

export default function MobileNavigation() {
  const { t } = useLanguage()
  const [open, setOpen] = useState(false)
  return <nav aria-label={t('v3_mobile_nav')} className="agrin-mobile-nav">
    {destinations.map(([path, label, Icon]) => <NavLink key={path} to={path} end={path === '/'} className={path === '/crop-scanner' ? 'agrin-mobile-scan' : undefined}>
      <Icon size={20} aria-hidden="true" /><span>{t(label)}</span>
    </NavLink>)}
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger><Ellipsis size={20} aria-hidden="true" /><span>{t('v3_more')}</span></SheetTrigger>
      <SheetContent closeLabel={t('v3_close')}>
        <SheetTitle className="text-lg font-bold">{t('v3_more')}</SheetTitle>
        <SheetDescription className="sr-only">{t('v3_mobile_nav')}</SheetDescription>
        <div className="my-3 divide-y divide-current/15">
          {more.map(([path, key, fallback]) => <NavLink to={path} key={path} className="block py-3 font-semibold" onClick={() => setOpen(false)}>{t(key, fallback)}</NavLink>)}
        </div>
        <LanguageSelector />
      </SheetContent>
    </Sheet>
  </nav>
}
