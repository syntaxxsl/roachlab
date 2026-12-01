import { useCallback, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import {
  Archive, ArchiveRestore, Bookmark, CircleDollarSign, Clock3, Film, Heart, Layers,
  ListVideo, MessageCircle, Play, RefreshCw, Share2, ShieldCheck, Sparkles, Timer,
  Trash2, TrendingUp, Clapperboard, CheckCircle2, Loader2,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation, useLiveEvents } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, SectionHeader,
  Stat, StatusBadge, Tabs, cn,
} from '../components/ui'
import { fmtInt, fmtMoney, fmtSec, timeAgo } from '../lib/format'

const FILTERS = [
  { value: 'all', label: 'Tümü' },
  { value: 'rendering', label: 'Render' },
  { value: 'ready', label: 'Hazır' },
  { value: 'published', label: 'Yayında' },
  { value: 'backup', label: 'Yedek Havuz' },
  { value: 'compilation', label: 'Derleme' },
]

export default function Media() {
  const { channelId, channel } = useChannel()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const mutation = useApiMutation()
  const { data: videos = [], isLoading } = useApi(`/api/videos?channel_id=${channelId ?? ''}`, {
    enabled: !!channelId,
    refetchInterval: 4000,
  })
  const { data: universe } = useApi('/api/universe')
  const { data: scripts = [] } = useApi('/api/scripts')
  const [filter, setFilter] = useState('all')
  const [progress, setProgress] = useState({})
  const [note, setNote] = useState({})
  const [compOpen, setCompOpen] = useState(false)
  const [comp, setComp] = useState({ series_id: '', video_ids: [] })
  const [safeZone, setSafeZone] = useState(true)

  useLiveEvents(
    useCallback(
      (event) => {
        const payload = event.payload || {}
        if (event.name === 'render.progress' && payload.video_id) {
          setProgress((prev) => ({ ...prev, [payload.video_id]: payload.progress }))
          if (payload.note) setNote((prev) => ({ ...prev, [payload.video_id]: payload.note }))
        }
        if (['render.complete', 'render.failed', 'compilation.complete'].includes(event.name)) {
          setTimeout(() => qc.invalidateQueries(), 400)
        }
      },
      [qc],
    ),
  )

  const stats = useMemo(() => {
    const rendering = videos.filter((v) => v.production_status === 'rendering').length
    const ready = videos.filter((v) => v.production_status === 'ready').length
    const published = videos.filter((v) => v.production_status === 'published').length
    const backup = videos.filter((v) => v.is_backup_pool).length
    const compilations = videos.filter((v) => v.is_compilation_60s).length
    const cost = videos.reduce((a, v) => a + Number(v.estimated_cost_usd || 0), 0)
    return { rendering, ready, published, backup, compilations, cost }
  }, [videos])

  const filtered = useMemo(() => {
    if (filter === 'backup') return videos.filter((v) => v.is_backup_pool)
    if (filter === 'compilation') return videos.filter((v) => v.is_compilation_60s)
    if (filter === 'all') return videos
    return videos.filter((v) => v.production_status === filter)
  }, [videos, filter])

  const readyForCompilation = useMemo(
    () =>
      videos.filter(
        (v) =>
          v.production_status === 'ready' &&
          !v.is_compilation_60s &&
          (!comp.series_id || String(v.series_id) === String(comp.series_id)) &&
          (!channelId || v.channel_id === channelId),
      ),
    [videos, comp.series_id, channelId],
  )

  const render = (video) =>
    mutation.mutate({ path: `/api/videos/${video.id}/render`, successMessage: 'Render başlatıldı' })

  const toggleBackup = (video) =>
    mutation.mutate({
      path: `/api/videos/${video.id}/backup?value=${!video.is_backup_pool}`,
      successMessage: video.is_backup_pool ? 'Videolar havuzdan çıkarıldı' : 'Video yedek havuza alındı',
    })

  const remove = (video) => {
    if (!window.confirm(`"${video.title}" silinsin mi?`)) return
    mutation.mutate({ method: 'DELETE', path: `/api/videos/${video.id}`, successMessage: 'Video silindi' })
  }

  const buildCompilation = () => {
    mutation.mutate(
      {
        path: '/api/videos/compilation',
        body: {
          channel_id: channelId,
          series_id: comp.series_id ? Number(comp.series_id) : null,
          video_ids: comp.video_ids,
        },
        successMessage: '60+ sn Creator Rewards derlemesi oluşturuldu',
      },
      { onSuccess: () => { setCompOpen(false); setComp({ series_id: '', video_ids: [] }) } },
    )
  }

  if (isLoading || !channel) return <PageSkeleton />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">MEDYA HATTI</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Render <span className="text-zinc-600">/</span> <span className="text-acid">yedek havuz & derleme</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · {videos.length} klip · {fmtMoney(stats.cost, 3)} toplam üretim maliyeti</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={() => qc.invalidateQueries()}>Yenile</Button>
          <Button size="sm" icon={ListVideo} onClick={() => setCompOpen(true)}>60+ sn Derleme</Button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <Stat label="Hazır Klip" value={fmtInt(stats.ready)} hint="Kuyruğa gönderilmeye hazır" icon={CheckCircle2} />
        <Stat label="Render" value={fmtInt(stats.rendering)} hint="Canlı ilerleme akışı" icon={Loader2} tone="amber" />
        <Stat label="Yayında" value={fmtInt(stats.published)} hint="TikTok'a gönderildi" icon={Play} tone="sky" />
        <Stat label="Yedek Havuz" value={fmtInt(stats.backup)} hint="Beklemedeki yedekler" icon={Archive} tone="zinc" />
        <Stat label="Derleme" value={fmtInt(stats.compilations)} hint="60+ sn Creator Rewards" icon={Layers} tone="sky" />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <Tabs tabs={FILTERS.map((f) => ({ ...f, count: f.value === 'all' ? videos.length : undefined }))} value={filter} onChange={setFilter} />
        <button
          onClick={() => setSafeZone((v) => !v)}
          className={cn(
            'flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-semibold transition',
            safeZone ? 'border-acid/30 bg-acid/10 text-acid' : 'border-white/10 bg-white/[0.04] text-zinc-500',
          )}
        >
          <ShieldCheck size={12} /> TikTok Safe-Zone {safeZone ? 'açık' : 'kapalı'}
        </button>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={Film}
          title="Bu filtrede klip yok"
          description="Stüdyodan bir senaryo üretip 'Render + Kuyruğa Gönder' ile buraya taşıyın."
          action={<Button size="sm" icon={Clapperboard} onClick={() => navigate('/studio')}>Stüdyoya git</Button>}
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
          {filtered.map((video) => {
            const pct = progress[video.id] ?? video.render_progress_pct ?? 0
            const rendering = video.production_status === 'rendering'
            const script = scripts.find((s) => s.id === video.script_id)
            return (
              <Panel key={video.id} className="group overflow-hidden">
                <div className="relative aspect-[9/16] w-full overflow-hidden bg-gradient-to-b from-[#14140f] to-[#0a0a0b]">
                  <img
                    src={`/api/videos/${video.id}/preview`}
                    alt={video.title}
                    loading="lazy"
                    className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.02]"
                  />
                  {safeZone && (
                    <>
                      <div className="pointer-events-none absolute inset-y-0 right-1.5 z-10 flex flex-col items-center justify-end gap-2.5 pb-20 text-white/80">
                        <div className="flex flex-col items-center gap-0.5"><Heart size={14} /><span className="mono text-[6.5px]">12,4B</span></div>
                        <div className="flex flex-col items-center gap-0.5"><MessageCircle size={14} /><span className="mono text-[6.5px]">418</span></div>
                        <div className="flex flex-col items-center gap-0.5"><Bookmark size={13} /><span className="mono text-[6.5px]">1,2B</span></div>
                        <div className="flex flex-col items-center gap-0.5"><Share2 size={14} /><span className="mono text-[6.5px]">76</span></div>
                      </div>
                      <div className="pointer-events-none absolute bottom-16 left-1.5 right-8 z-10 rounded border border-dashed border-acid/45 px-1.5 py-1">
                        <p className="text-[7.5px] leading-tight text-white/90">Altyazı güvenli alanı — ikonların altında kalıyorsa taşır.</p>
                      </div>
                    </>
                  )}
                  <div className="absolute inset-x-0 top-0 flex items-start justify-between p-2">
                    <StatusBadge status={video.production_status} />
                    <div className="flex flex-col items-end gap-1">
                      {video.is_compilation_60s && <Badge tone="violet">60s derleme</Badge>}
                      {video.is_backup_pool && <Badge tone="zinc">yedek</Badge>}
                    </div>
                  </div>
                  <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/90 via-black/50 to-transparent p-2.5 pt-8">
                    <p className="line-clamp-2 text-[11.5px] font-semibold leading-snug text-zinc-100">{video.title}</p>
                    <div className="mono mt-1 flex items-center gap-2 text-[9px] text-zinc-400">
                      <span className="flex items-center gap-1"><Timer size={9} />{fmtSec(video.duration_sec)}</span>
                      <span className="flex items-center gap-1"><CircleDollarSign size={9} />{fmtMoney(video.estimated_cost_usd, 3)}</span>
                      <span className="ml-auto">{fmtCompactViews(video.views)} izlenme</span>
                    </div>
                  </div>
                  {rendering && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/55 backdrop-blur-[1px]">
                      <p className="mono text-2xl font-bold text-acid">{Math.round(pct)}%</p>
                      <p className="mt-1 px-4 text-center text-[9px] text-zinc-400">{note[video.id] || 'Render motoru çalışıyor…'}</p>
                      <div className="mt-3 w-3/4"><Progress value={pct} striped /></div>
                    </div>
                  )}
                </div>

                <div className="p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-[10px] text-zinc-500">{video.channel_name} · {script?.pattern_name || 'klip'}</p>
                      <p className="mt-0.5 text-[9px] text-zinc-600">{timeAgo(video.created_at)} · {video.provider_used}</p>
                    </div>
                    {video.momentum_score > 0 && (
                      <Badge tone={video.is_winner_candidate ? 'lime' : 'zinc'}>
                        <TrendingUp size={9} /> {Number(video.momentum_score).toFixed(2)}x
                      </Badge>
                    )}
                  </div>
                  <div className="mt-2 flex items-center gap-1.5">
                    {video.production_status !== 'published' && (
                      <Button
                        size="xs"
                        variant={video.production_status === 'ready' ? 'outline' : 'primary'}
                        icon={Play}
                        className="flex-1"
                        onClick={() => render(video)}
                        loading={rendering || mutation.isPending}
                      >
                        {video.production_status === 'ready' ? 'Yeniden' : 'Render'}
                      </Button>
                    )}
                    <Button
                      size="xs"
                      variant="secondary"
                      icon={video.is_backup_pool ? ArchiveRestore : Archive}
                      onClick={() => toggleBackup(video)}
                      title={video.is_backup_pool ? 'Havuzdan çıkar' : 'Yedek havuza at'}
                    />
                    <Button size="xs" variant="ghost" icon={Trash2} onClick={() => remove(video)} title="Sil" />
                  </div>
                </div>
              </Panel>
            )
          })}
        </div>
      )}

      <Modal
        open={compOpen}
        onClose={() => setCompOpen(false)}
        title="60+ sn Creator Rewards Derlemesi"
        subtitle="Aynı seriden 5–6 kısa videoyu tek uzun videoda birleştir. Gelir kapısı açılır."
        width="max-w-2xl"
        footer={
          <>
            <Button variant="ghost" onClick={() => setCompOpen(false)}>İptal</Button>
            <Button icon={Sparkles} onClick={buildCompilation} loading={mutation.isPending} disabled={comp.video_ids.length < 5}>
              Derlemeyi oluştur ({comp.video_ids.length})
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <Field label="Mini seri filtresi">
            <select value={comp.series_id} onChange={(e) => setComp({ ...comp, series_id: e.target.value, video_ids: [] })} className="select text-xs">
              <option value="">Tüm seriler</option>
              {(universe?.series || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select>
          </Field>
          <div className="max-h-[320px] space-y-1.5 overflow-y-auto pr-1">
            {readyForCompilation.length === 0 && (
              <p className="rounded-lg border border-dashed border-white/10 p-4 text-center text-[11px] text-zinc-500">
                Derlemeye uygun hazır video yok. Önce render tamamlayın.
              </p>
            )}
            {readyForCompilation.map((video) => {
              const checked = comp.video_ids.includes(video.id)
              return (
                <button
                  key={video.id}
                  onClick={() =>
                    setComp((prev) => ({
                      ...prev,
                      video_ids: checked ? prev.video_ids.filter((id) => id !== video.id) : [...prev.video_ids, video.id],
                    }))
                  }
                  className={cn(
                    'flex w-full items-center gap-3 rounded-xl border p-2 text-left transition',
                    checked ? 'border-acid/35 bg-acid/[0.07]' : 'border-white/[0.07] bg-white/[0.02] hover:border-white/15',
                  )}
                >
                  <img src={`/api/videos/${video.id}/preview`} alt="" className="h-14 w-8 rounded object-cover" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[11px] font-semibold text-zinc-200">{video.title}</p>
                    <p className="text-[9px] text-zinc-500">{fmtSec(video.duration_sec)} · {video.channel_name}</p>
                  </div>
                  <span className={cn('flex h-4 w-4 items-center justify-center rounded border', checked ? 'border-acid bg-acid text-obsidian' : 'border-white/20')}>
                    {checked && <CheckCircle2 size={11} />}
                  </span>
                </button>
              )
            })}
          </div>
          <p className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2.5 text-[10px] leading-relaxed text-zinc-500">
            Seçilen kliplerin toplamı: <span className="mono text-zinc-200">
              {fmtSec(readyForCompilation.filter((v) => comp.video_ids.includes(v.id)).reduce((a, v) => a + v.duration_sec, 0))}
            </span> · Hedef 60+ saniye. Derleme yeni bir medya kartı olarak oluşturulur.
          </p>
        </div>
      </Modal>
    </div>
  )
}

function fmtCompactViews(value) {
  const n = Number(value) || 0
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}B`
  return String(n)
}
