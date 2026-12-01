import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import {
  Search, Layers, Sparkles, Radar, Film, RefreshCw, Activity, CornerDownLeft, Command, Zap,
} from 'lucide-react'
import { NAV_ITEMS } from '../lib/nav'
import { useApiMutation } from '../lib/api'
import { cn } from './ui'

const ACTIONS = [
  {
    id: 'batch',
    label: 'Toplu üretim başlat',
    description: '14 bölümlük haftalık senaryo + kuyruk paketi',
    icon: Layers,
    group: 'Hızlı aksiyon',
    run: (mutate) => mutate({ path: '/api/scripts/batch', body: { count: 14, auto_schedule: true }, successMessage: 'Haftalık 14 bölüm üretildi' }),
  },
  {
    id: 'new-script',
    label: 'Yeni senaryo üret',
    description: 'Eleştirmen onaylı tek bölüm',
    icon: Sparkles,
    group: 'Hızlı aksiyon',
    run: (mutate) => mutate({ path: '/api/scripts/generate', body: {}, successMessage: 'Senaryo üretildi' }),
  },
  {
    id: 'scan',
    label: 'Radar taraması yap',
    description: 'TikTok / Reels / Shorts trendlerini tara',
    icon: Radar,
    group: 'Hızlı aksiyon',
    run: (mutate) => mutate({ path: '/api/radar/scan', successMessage: 'Radar tarandı, yeni trendler eklendi' }),
  },
  {
    id: 'compilation',
    label: '60+ sn derleme oluştur',
    description: 'Creator Rewards için 5-6 bölümü birleştir',
    icon: Film,
    group: 'Hızlı aksiyon',
    run: (mutate) => mutate({ path: '/api/videos/compilation', body: {}, successMessage: 'Derleme hazırlanıyor' }),
  },
]

export default function CommandPalette({ open, onClose, onOpenActivity }) {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const mutation = useApiMutation()
  const [query, setQuery] = useState('')
  const [cursor, setCursor] = useState(0)
  const inputRef = useRef(null)

  const results = useMemo(() => {
    const q = query.trim().toLowerCase()
    const pages = NAV_ITEMS.map((item) => ({
      id: `nav-${item.to}`,
      label: item.label,
      description: item.description,
      icon: item.icon,
      group: 'Sayfa',
      run: () => navigate(item.to),
    }))
    const actions = ACTIONS.map((action) => ({ ...action, run: () => action.run(mutation.mutate) }))
    const extras = [
      {
        id: 'activity',
        label: 'Canlı aktivite çekmecesini aç',
        description: 'Render, eleştirmen ve yayın olayları',
        icon: Activity,
        group: 'Hızlı aksiyon',
        run: onOpenActivity,
      },
      {
        id: 'refresh',
        label: 'Tüm verileri yenile',
        description: 'React Query önbelleğini temizle',
        icon: RefreshCw,
        group: 'Hızlı aksiyon',
        run: () => qc.invalidateQueries(),
      },
    ]
    const all = [...pages, ...actions, ...extras]
    if (!q) return all
    return all.filter((item) => `${item.label} ${item.description}`.toLowerCase().includes(q))
  }, [query, navigate, onOpenActivity, qc, mutation])

  useEffect(() => {
    if (open) {
      setQuery('')
      setCursor(0)
      setTimeout(() => inputRef.current?.focus(), 30)
    }
  }, [open])

  useEffect(() => setCursor(0), [query])

  useEffect(() => {
    if (!open) return
    const handler = (event) => {
      if (event.key === 'Escape') onClose()
      if (event.key === 'ArrowDown') {
        event.preventDefault()
        setCursor((c) => Math.min(results.length - 1, c + 1))
      }
      if (event.key === 'ArrowUp') {
        event.preventDefault()
        setCursor((c) => Math.max(0, c - 1))
      }
      if (event.key === 'Enter' && results[cursor]) {
        event.preventDefault()
        results[cursor].run()
        onClose()
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [open, results, cursor, onClose])

  if (!open) return null

  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-start justify-center bg-black/65 px-4 pt-[12vh] backdrop-blur-sm" onMouseDown={onClose}>
      <div className="panel w-full max-w-xl overflow-hidden shadow-2xl" onMouseDown={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-3 border-b border-white/[0.08] px-4 py-3.5">
          <Search size={17} className="shrink-0 text-zinc-500" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Sayfa, aksiyon veya komut ara…"
            className="flex-1 bg-transparent text-sm text-zinc-100 outline-none placeholder:text-zinc-600"
          />
          <span className="mono rounded border border-white/10 bg-white/[0.04] px-1.5 py-0.5 text-[10px] text-zinc-500">ESC</span>
        </div>
        <div className="max-h-[52vh] overflow-y-auto p-2">
          {results.length === 0 && (
            <div className="px-3 py-8 text-center text-xs text-zinc-500">Sonuç bulunamadı.</div>
          )}
          {results.map((item, index) => (
            <button
              key={item.id}
              onMouseEnter={() => setCursor(index)}
              onClick={() => {
                item.run()
                onClose()
              }}
              className={cn(
                'flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition',
                index === cursor ? 'bg-acid/[0.09] ring-1 ring-inset ring-acid/20' : 'hover:bg-white/[0.04]',
              )}
            >
              <span className={cn('flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border', index === cursor ? 'border-acid/25 bg-acid/10 text-acid' : 'border-white/10 bg-white/[0.04] text-zinc-400')}>
                <item.icon size={15} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-xs font-semibold text-zinc-200">{item.label}</span>
                <span className="block truncate text-[10px] text-zinc-500">{item.description}</span>
              </span>
              <span className="mono hidden shrink-0 text-[9px] uppercase tracking-wider text-zinc-600 sm:block">{item.group}</span>
              {index === cursor && <CornerDownLeft size={13} className="shrink-0 text-acid" />}
            </button>
          ))}
        </div>
        <div className="flex items-center justify-between border-t border-white/[0.08] bg-white/[0.015] px-4 py-2.5 text-[10px] text-zinc-600">
          <span className="flex items-center gap-2">
            <span className="mono rounded border border-white/10 px-1 py-0.5">↑</span>
            <span className="mono rounded border border-white/10 px-1 py-0.5">↓</span> gezin
            <span className="mono rounded border border-white/10 px-1 py-0.5">↵</span> aç
          </span>
          <span className="flex items-center gap-1.5"><Command size={11} /> RoachLab komut paleti</span>
        </div>
      </div>
    </div>,
    document.body,
  )
}
