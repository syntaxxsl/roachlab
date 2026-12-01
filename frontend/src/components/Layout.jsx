import { useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import {
  Activity, AlertTriangle, Bell, ChevronDown, Command, LogOut, Menu, Power, Radio, Search, ShieldAlert,
  Sparkles, X, Zap, LayoutGrid,
} from 'lucide-react'
import { ChannelProvider, useChannel } from './ChannelContext'
import { useApi, useApiMutation, useLiveEvents } from '../lib/api'
import { useAuth } from '../lib/auth'
import { NAV_ITEMS, NAV_SECTIONS, PAGE_TITLES } from '../lib/nav'
import { Badge, Button, cn } from './ui'
import CommandPalette from './CommandPalette'
import ActivityDrawer from './ActivityDrawer'
import Toaster from './Toaster'

function Logo({ compact = false }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-acid/30 bg-acid/10 shadow-[0_0_24px_-6px_rgba(163,230,53,.4)]">
        <svg viewBox="0 0 32 32" className="h-5 w-5">
          <path d="M11 9 Q8 4 5 3 M21 9 Q24 4 27 3" stroke="#A3E635" strokeWidth="2" fill="none" strokeLinecap="round" />
          <ellipse cx="16" cy="19" rx="8" ry="9.5" fill="#A3E635" />
          <circle cx="13" cy="17" r="1.6" fill="#09090B" />
          <circle cx="19" cy="17" r="1.6" fill="#09090B" />
          <path d="M13 24 Q16 26 19 24" stroke="#09090B" strokeWidth="1.4" fill="none" strokeLinecap="round" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <p className="font-display text-[15px] font-extrabold tracking-tight text-zinc-50">RoachLab</p>
          <p className="mono text-[8.5px] font-semibold tracking-[0.22em] text-acid/80">PRO STUDIO · v2</p>
        </div>
      )}
    </div>
  )
}

function ChannelSelect() {
  const { channels, channelId, setChannelId, channel } = useChannel()
  return (
    <div className="relative hidden items-center gap-1.5 sm:flex">
      <span className="h-2 w-2 rounded-full" style={{ background: channel?.brand_color || '#A3E635' }} />
      <select
        value={channelId || ''}
        onChange={(e) => setChannelId(Number(e.target.value))}
        className="h-8 max-w-[170px] cursor-pointer appearance-none rounded-lg border border-white/10 bg-white/[0.04] pl-2 pr-7 text-[11px] font-semibold text-zinc-200 outline-none hover:bg-white/[0.07] focus:border-acid/40"
        aria-label="Kanal seç"
      >
        {channels.map((item) => (
          <option key={item.id} value={item.id} className="bg-[#111114]">
            {item.name}
          </option>
        ))}
      </select>
      <ChevronDown size={12} className="pointer-events-none absolute right-2 text-zinc-500" />
    </div>
  )
}

function Sidebar({ onOpenActivity, unseen }) {
  return (
    <aside className="fixed inset-y-0 left-0 z-40 hidden w-[244px] flex-col border-r border-white/[0.07] bg-[#0A0A0C]/90 backdrop-blur-xl lg:flex">
      <div className="flex h-16 items-center border-b border-white/[0.06] px-4">
        <Logo />
      </div>
      <nav className="flex-1 overflow-y-auto px-3 py-4">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label} className="mb-5">
            <p className="label-xs mb-2 px-2.5">{section.label}</p>
            <div className="space-y-0.5">
              {section.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    cn(
                      'group flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-[12.5px] font-medium transition',
                      isActive
                        ? 'bg-acid/[0.11] text-acid shadow-[inset_0_0_0_1px_rgba(163,230,53,.16)]'
                        : 'text-zinc-500 hover:bg-white/[0.04] hover:text-zinc-200',
                    )
                  }
                >
                  {({ isActive }) => (
                    <>
                      <item.icon size={15} className={isActive ? 'text-acid' : 'text-zinc-500 group-hover:text-zinc-300'} />
                      <span className="flex-1 truncate">{item.label}</span>
                      {isActive && <span className="h-1.5 w-1.5 rounded-full bg-acid" />}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="px-3 pb-3">
        <button
          onClick={onOpenActivity}
          className="mb-2 flex w-full items-center gap-2.5 rounded-xl border border-white/[0.08] bg-white/[0.025] px-3 py-2.5 text-left transition hover:border-white/15 hover:bg-white/[0.05]"
        >
          <Activity size={14} className="text-acid" />
          <div className="min-w-0 flex-1">
            <p className="text-[11px] font-semibold text-zinc-200">Canlı Aktivite</p>
            <p className="text-[9px] text-zinc-500">Render · yayın · metrik</p>
          </div>
          {unseen > 0 && (
            <span className="mono rounded-full bg-acid px-1.5 py-0.5 text-[9px] font-bold text-obsidian">{Math.min(99, unseen)}</span>
          )}
        </button>
        <div className="rounded-xl border border-acid/15 bg-gradient-to-br from-acid/[0.08] to-transparent p-3">
          <div className="flex items-center gap-1.5">
            <Zap size={11} className="text-acid" />
            <p className="text-[10px] font-semibold text-zinc-200">Simülasyon Modu</p>
          </div>
          <p className="mt-1 text-[9.5px] leading-relaxed text-zinc-500">
            API anahtarı girilmeden tüm hat çalışır. Anahtarlar Ayarlar'da maskeli durur.
          </p>
          <div className="mt-2 flex items-center gap-1.5 text-[8.5px] text-acid/80">
            <span className="h-1 w-1 animate-pulse rounded-full bg-acid" />
            <span className="mono">v2.0.0 · Render Ready</span>
          </div>
        </div>
      </div>
    </aside>
  )
}

function MobileMenu({ open, onClose, onOpenActivity }) {
  return (
    <>
      <div className={cn('fixed inset-0 z-[80] bg-black/60 backdrop-blur-sm transition', open ? 'opacity-100' : 'pointer-events-none opacity-0')} onClick={onClose} />
      <div className={cn('fixed bottom-0 left-0 right-0 z-[85] rounded-t-2xl border-t border-white/10 bg-[#0C0C0F] p-4 pb-8 transition-transform duration-300', open ? 'translate-y-0' : 'translate-y-full')}>
        <div className="mb-3 flex items-center justify-between">
          <Logo />
          <button onClick={onClose} className="rounded-lg p-2 text-zinc-500 hover:bg-white/5"><X size={18} /></button>
        </div>
        <div className="grid grid-cols-2 gap-2">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn('flex items-center gap-2 rounded-xl border px-3 py-3 text-xs font-semibold', isActive ? 'border-acid/25 bg-acid/10 text-acid' : 'border-white/[0.08] bg-white/[0.03] text-zinc-300')
              }
            >
              <item.icon size={15} />
              {item.label}
            </NavLink>
          ))}
          <button
            onClick={() => { onClose(); onOpenActivity() }}
            className="col-span-2 flex items-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.03] px-3 py-3 text-xs font-semibold text-zinc-300"
          >
            <Activity size={15} className="text-acid" /> Canlı Aktivite
          </button>
        </div>
      </div>
    </>
  )
}

function MobileDock() {
  const [menuOpen, setMenuOpen] = useState(false)
  const dock = [
    { to: '/', label: 'Merkez', icon: LayoutGrid },
    { to: '/studio', label: 'Stüdyo', icon: Sparkles },
    { to: '/schedule', label: 'Takvim', icon: Radio },
    { to: '/analytics', label: 'Analiz', icon: Activity },
  ]
  return (
    <>
      <nav className="fixed bottom-0 left-0 right-0 z-[60] border-t border-white/[0.08] bg-[#0A0A0C]/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden">
        <div className="grid grid-cols-5">
          {dock.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) => cn('flex flex-col items-center gap-1 py-2.5 text-[9px] font-semibold', isActive ? 'text-acid' : 'text-zinc-500')}
            >
              {({ isActive }) => (
                <>
                  <item.icon size={18} strokeWidth={isActive ? 2.4 : 1.8} />
                  {item.label}
                  <span className={cn('h-0.5 w-4 rounded-full', isActive ? 'bg-acid' : 'bg-transparent')} />
                </>
              )}
            </NavLink>
          ))}
          <button onClick={() => setMenuOpen(true)} className="flex flex-col items-center gap-1 py-2.5 text-[9px] font-semibold text-zinc-500">
            <Menu size={18} strokeWidth={1.8} />
            Menü
            <span className="h-0.5 w-4 rounded-full bg-transparent" />
          </button>
        </div>
      </nav>
      <MobileMenu open={menuOpen} onClose={() => setMenuOpen(false)} onOpenActivity={() => {}} />
    </>
  )
}

function Shell() {
  const location = useLocation()
  const qc = useQueryClient()
  const { signOut } = useAuth()
  const guardMutation = useApiMutation()
  const { data: guard } = useApi('/api/guard/status', { refetchInterval: 20000 })
  const killActive = Boolean(guard?.kill_switch_active)
  const budgetExceeded = Boolean(guard?.budget?.exceeded)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [events, setEvents] = useState([])
  const [connected, setConnected] = useState(false)
  const [unseen, setUnseen] = useState(0)
  const invalidateTimer = useRef(null)
  const page = PAGE_TITLES[location.pathname] || { title: 'RoachLab', subtitle: '' }

  useLiveEvents(
    useCallback(
      (event) => {
        setConnected(true)
        setEvents((prev) => [{ ...event }, ...prev].slice(0, 90))
        setUnseen((n) => (drawerOpen ? 0 : n + 1))
        clearTimeout(invalidateTimer.current)
        invalidateTimer.current = setTimeout(() => qc.invalidateQueries(), 250)
      },
      [qc, drawerOpen],
    ),
  )

  useEffect(() => {
    const handler = (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setPaletteOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [])

  useEffect(() => {
    if (drawerOpen) setUnseen(0)
  }, [drawerOpen])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [location.pathname])

  return (
    <div className="min-h-screen lg:pl-[244px]">
      <Sidebar onOpenActivity={() => setDrawerOpen(true)} unseen={unseen} />

      <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-[#09090B]/85 backdrop-blur-xl">
        <div className="flex h-16 items-center gap-3 px-4 lg:px-7">
          <div className="lg:hidden">
            <Logo compact />
          </div>
          <div className="min-w-0 flex-1">
            <div className="hidden items-center gap-2 text-[10px] text-zinc-600 lg:flex">
              <span>RoachLab</span>
              <span>/</span>
              <span className="text-zinc-400">{page.title}</span>
            </div>
            <h1 className="truncate font-display text-[15px] font-bold text-zinc-50 lg:text-[16px]">{page.title}</h1>
          </div>

          <ChannelSelect />

          <button
            onClick={() => setPaletteOpen(true)}
            className="hidden h-8 items-center gap-2 rounded-lg border border-white/10 bg-white/[0.035] px-2.5 text-[11px] text-zinc-500 transition hover:border-white/20 hover:text-zinc-200 md:flex"
          >
            <Search size={13} />
            Komut ara
            <span className="mono ml-2 flex items-center gap-0.5 rounded border border-white/10 bg-white/[0.04] px-1 py-0.5 text-[9px]">
              <Command size={9} />K
            </span>
          </button>
          <button onClick={() => setPaletteOpen(true)} className="rounded-lg border border-white/10 bg-white/[0.035] p-2 text-zinc-400 md:hidden" aria-label="Komut paleti">
            <Command size={15} />
          </button>

          <button
            onClick={() =>
              guardMutation.mutate({
                path: '/api/guard/kill-switch',
                body: { active: !killActive },
                successMessage: killActive ? 'Acil durdurma kaldırıldı — hat yeniden açık' : 'ACİL DURDURMA AKTİF — tüm otomatik üretim ve paylaşım durdu',
              })
            }
            title={killActive ? 'Acil durdurmayı kaldır' : 'Tüm otomatik üretimi ve TikTok paylaşımını durdur'}
            aria-pressed={killActive}
            className={cn(
              'flex h-8 items-center gap-1.5 rounded-lg border px-2 text-[10.5px] font-semibold transition sm:px-2.5 sm:text-[11px]',
              killActive
                ? 'border-crimson/60 bg-crimson/25 text-[#FCA5A5] shadow-[0_0_24px_-8px_rgba(239,68,68,.8)]'
                : 'border-crimson/30 bg-crimson/10 text-[#FCA5A5] hover:bg-crimson/20',
            )}
          >
            <Power size={13} />
            <span className="hidden sm:inline">{killActive ? 'Durduruldu' : 'Acil Durdur'}</span>
            {killActive && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-crimson" />}
          </button>

          {budgetExceeded && (
            <span
              title={`Günlük harcama limiti aşıldı: $${Number(guard?.budget?.spent_usd || 0).toFixed(2)} / $${Number(guard?.budget?.cap_usd || 0).toFixed(2)}`}
              className="hidden items-center gap-1 rounded-lg border border-amber/35 bg-amber/10 px-2 py-1.5 text-[9.5px] font-semibold text-amber md:flex"
            >
              <AlertTriangle size={11} /> Limit aşıldı
            </span>
          )}

          <button
            onClick={() => setDrawerOpen(true)}
            className="relative rounded-lg border border-white/10 bg-white/[0.035] p-2 text-zinc-400 transition hover:text-zinc-100"
            aria-label="Canlı aktivite"
          >
            <Bell size={15} />
            {unseen > 0 && <span className="absolute -right-1 -top-1 flex h-3.5 min-w-3.5 items-center justify-center rounded-full bg-acid px-0.5 text-[8px] font-bold text-obsidian">{Math.min(9, unseen)}</span>}
          </button>

          <div className="hidden items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.025] py-1 pl-1 pr-2.5 sm:flex">
            <div className="flex h-6 w-6 items-center justify-center rounded-md bg-gradient-to-br from-acid/30 to-amber/20 text-[9px] font-bold text-zinc-100">OP</div>
            <div className="leading-none">
              <p className="text-[10px] font-semibold text-zinc-200">Operatör</p>
              <p className="mt-0.5 text-[8px] text-zinc-500">Pro Plan</p>
            </div>
          </div>

          <button
            onClick={signOut}
            className="rounded-lg border border-white/10 bg-white/[0.035] p-2 text-zinc-400 transition hover:border-crimson/30 hover:text-[#FCA5A5]"
            aria-label="Çıkış yap"
            title="Çıkış Yap"
          >
            <LogOut size={15} />
          </button>
        </div>
        <div className="flex items-center gap-2 border-t border-white/[0.04] px-4 py-1.5 lg:hidden">
          <Badge tone="lime" dot>Canlı</Badge>
          <span className="truncate text-[10px] text-zinc-600">{page.subtitle}</span>
        </div>
        {killActive && (
          <div className="flex items-center gap-2 border-t border-crimson/30 bg-crimson/[0.13] px-4 py-1.5 text-[10px] font-semibold text-[#FCA5A5] lg:px-7">
            <ShieldAlert size={12} className="shrink-0" />
            <span className="truncate">
              ACİL DURDURMA AKTİF — TikTok paylaşımı, zamanlayıcı işleri ve yeni üretimler durduruldu. Kaldırmak için kırmızı butona dokunun.
            </span>
          </div>
        )}
      </header>

      <main className="safe-bottom mx-auto w-full max-w-[1560px] px-4 py-5 lg:px-7 lg:py-6">
        <Outlet />
      </main>

      <MobileDock />
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onOpenActivity={() => {
          setPaletteOpen(false)
          setDrawerOpen(true)
        }}
      />
      <ActivityDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} events={events} connected={connected} />
      <Toaster />
    </div>
  )
}

export default function Layout() {
  return (
    <ChannelProvider>
      <Shell />
    </ChannelProvider>
  )
}
