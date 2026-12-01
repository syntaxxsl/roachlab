import { useMemo, useState } from 'react'
import {
  Activity, AlertTriangle, CheckCircle2, Clapperboard, Radio, X, Zap,
  BrainCircuit, ScanLine, UploadCloud,
} from 'lucide-react'
import { Badge, cn } from './ui'
import { fmtTime } from '../lib/format'

const LABELS = {
  'render.start': 'Render başladı',
  'render.progress': 'Render ilerlemesi',
  'render.complete': 'Render tamamlandı',
  'render.failed': 'Render hatası',
  'compilation.start': 'Derleme başladı',
  'compilation.complete': 'Derleme hazır',
  'generation.start': 'Senaryo üretimi başladı',
  'generation.script': 'Senaryo taslağı hazır',
  'critic.scored': 'Eleştirmen puanladı',
  'critic.revised': 'Eleştirmen revize etti',
  'compliance.scanned': 'Compliance taraması',
  'script.created': 'Senaryo kaydedildi',
  'script.produced': 'Stüdyodan üretime',
  'publish.uploading': 'TikTok yüklemesi',
  'publish.success': 'Yayın başarılı',
  'publish.retry': 'Yeniden deneme',
  'publish.dead_letter': 'Dead-Letter',
  'publish.throttled': 'Limit koruması',
  'metrics.synced': 'Metrik senkronu',
  'batch.start': 'Toplu üretim',
  'batch.complete': 'Toplu üretim bitti',
  'radar.scanned': 'Radar taraması',
  'radar.adapted': 'Trend hijack',
  'radar.converted': 'Kalıba dönüştürüldü',
  'seed.completed': 'Demo verisi yüklendi',
  'telegram.sent': 'Telegram bildirimi',
  'schedule.created': 'Kuyruğa eklendi',
  'schedule.updated': 'Kuyruk güncellendi',
  'schedule.cancelled': 'Kuyruktan iptal',
  'schedule.backup': 'Yedek havuza taşındı',
  'winner.created': 'Kazanan çoğaltıldı',
  'comment.created': 'Yorum eklendi',
  'video.updated': 'Video güncellendi',
  'settings.updated': 'Ayarlar güncellendi',
  'lore.created': 'Evren hafızasına eklendi',
  'channel.updated': 'Kanal güncellendi',
  'server.ready': 'Sunucu hazır',
  'metrics.error': 'Metrik hatası',
  'scheduler.error': 'Zamanlayıcı hatası',
}

function eventMeta(name) {
  if (/failed|error|dead_letter/.test(name)) return { icon: AlertTriangle, tone: 'text-crimson', bg: 'bg-crimson/10', line: 'border-crimson/25' }
  if (/complete|success|created|ready|scanned|revised/.test(name)) return { icon: CheckCircle2, tone: 'text-acid', bg: 'bg-acid/10', line: 'border-acid/20' }
  if (/critic|generation|lore|winner/.test(name)) return { icon: BrainCircuit, tone: 'text-violet-300', bg: 'bg-violet-400/10', line: 'border-violet-400/20' }
  if (/publish|upload|telegram|schedule/.test(name)) return { icon: UploadCloud, tone: 'text-sky-300', bg: 'bg-sky-400/10', line: 'border-sky-400/20' }
  if (/radar|compliance/.test(name)) return { icon: ScanLine, tone: 'text-amber', bg: 'bg-amber/10', line: 'border-amber/20' }
  if (/render|compilation|video/.test(name)) return { icon: Clapperboard, tone: 'text-amber', bg: 'bg-amber/10', line: 'border-amber/20' }
  return { icon: Zap, tone: 'text-zinc-300', bg: 'bg-white/[0.05]', line: 'border-white/10' }
}

function describe(event) {
  const p = event.payload || {}
  if (p.progress !== undefined) return `${p.title || 'Video'} · %${p.progress}${p.note ? ` · ${p.note}` : ''}`
  if (p.score !== undefined) return `${p.title || 'Senaryo'} · ${Number(p.score).toFixed(1)}/10${p.verdict ? ` · ${p.verdict}` : ''}`
  if (p.title) return p.title
  if (p.done !== undefined) return `${p.done}/${p.total} tamamlandı`
  if (p.error) return String(p.error).slice(0, 120)
  if (p.new_items !== undefined) return `${p.new_items} yeni trend`
  if (p.keys) return p.keys.join(', ')
  return ''
}

export default function ActivityDrawer({ open, onClose, events, connected }) {
  const [filter, setFilter] = useState('all')
  const filtered = useMemo(() => {
    if (filter === 'errors') return events.filter((e) => /failed|error|dead_letter/.test(e.name))
    if (filter === 'publish') return events.filter((e) => /publish|schedule|telegram/.test(e.name))
    return events
  }, [events, filter])

  return (
    <>
      <div
        className={cn('fixed inset-0 z-[70] bg-black/50 backdrop-blur-[2px] transition-opacity', open ? 'opacity-100' : 'pointer-events-none opacity-0')}
        onClick={onClose}
      />
      <aside
        className={cn(
          'fixed right-0 top-0 z-[75] flex h-full w-full max-w-[390px] flex-col border-l border-white/10 bg-[#0C0C0F]/98 shadow-2xl backdrop-blur-xl transition-transform duration-300',
          open ? 'translate-x-0' : 'translate-x-full',
        )}
      >
        <div className="flex items-center justify-between border-b border-white/[0.08] px-4 py-3.5">
          <div className="flex items-center gap-2">
            <div className="rounded-lg border border-acid/20 bg-acid/10 p-1.5 text-acid">
              <Activity size={15} />
            </div>
            <div>
              <p className="text-sm font-semibold text-zinc-100">Canlı Aktivite</p>
              <p className="text-[10px] text-zinc-500">SSE · gerçek zamanlı olay akışı</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={connected ? 'lime' : 'red'} dot>{connected ? 'Canlı' : 'Bağlanıyor'}</Badge>
            <button onClick={onClose} className="rounded-lg p-1.5 text-zinc-500 hover:bg-white/5 hover:text-zinc-200">
              <X size={17} />
            </button>
          </div>
        </div>

        <div className="flex gap-1 border-b border-white/[0.06] px-4 py-2.5">
          {[
            { id: 'all', label: 'Tümü' },
            { id: 'publish', label: 'Yayın' },
            { id: 'errors', label: 'Hatalar' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setFilter(tab.id)}
              className={cn(
                'rounded-lg px-2.5 py-1 text-[11px] font-medium transition',
                filter === tab.id ? 'bg-white/[0.08] text-zinc-100' : 'text-zinc-500 hover:text-zinc-300',
              )}
            >
              {tab.label}
            </button>
          ))}
          <span className="ml-auto mono self-center text-[10px] text-zinc-600">{events.length} olay</span>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-3">
          {filtered.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
              <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-3 text-zinc-600">
                <Radio size={20} />
              </div>
              <p className="text-xs font-medium text-zinc-400">Henüz olay yok</p>
              <p className="max-w-[220px] text-[11px] leading-relaxed text-zinc-600">
                Render, eleştirmen veya yayın adımları başladığında burada canlı görünür.
              </p>
            </div>
          ) : (
            <ol className="space-y-1.5">
              {filtered.map((event, index) => {
                const meta = eventMeta(event.name)
                const Icon = meta.icon
                return (
                  <li key={`${event.ts}-${event.name}-${index}`} className={cn('flex gap-2.5 rounded-xl border bg-white/[0.015] px-2.5 py-2.5', meta.line)}>
                    <div className={cn('mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg', meta.bg, meta.tone)}>
                      <Icon size={13} />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-baseline justify-between gap-2">
                        <p className="truncate text-[11px] font-semibold text-zinc-200">{LABELS[event.name] || event.name}</p>
                        <span className="mono shrink-0 text-[9px] text-zinc-600">{fmtTime(event.ts)}</span>
                      </div>
                      {describe(event) && <p className="mt-0.5 line-clamp-2 text-[10.5px] leading-snug text-zinc-500">{describe(event)}</p>}
                    </div>
                  </li>
                )
              })}
            </ol>
          )}
        </div>

        <div className="border-t border-white/[0.08] px-4 py-3 text-[10px] text-zinc-600">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-acid" />
            Render · Eleştirmen · Yayın · Metrik olayları
          </span>
        </div>
      </aside>
    </>
  )
}
