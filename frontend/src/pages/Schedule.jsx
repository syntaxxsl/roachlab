import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertOctagon, Archive, CalendarClock, CheckCircle2, Clock3, Columns3, GripVertical,
  PlayCircle, RefreshCw, RotateCcw, Send, Trash2, UploadCloud, XCircle, Zap, ArrowRight,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Modal, PageSkeleton, Panel, Progress, SectionHeader, Stat,
  StatusBadge, Tabs, cn,
} from '../components/ui'
import { countdown, fmtDateTime, fmtSec, fmtTime, timeAgo } from '../lib/format'

const COLUMNS = [
  { id: 'awaiting_approval', label: 'Onay Bekliyor', icon: Clock3, tone: 'amber', hint: 'Operatör onayı gerekli' },
  { id: 'queued', label: 'Kuyrukta', icon: Send, tone: 'sky', hint: 'Otomatik yayına hazır' },
  { id: 'uploading', label: 'Yükleniyor', icon: UploadCloud, tone: 'violet', hint: 'TikTok API çağrısı' },
  { id: 'published', label: 'Yayında', icon: CheckCircle2, tone: 'lime', hint: 'Canlıda' },
  { id: 'dead_letter', label: 'Dead-Letter', icon: AlertOctagon, tone: 'red', hint: '3 deneme tükendi' },
]

const TONE_TEXT = {
  amber: 'text-amber', sky: 'text-sky-300', violet: 'text-violet-300', lime: 'text-acid', red: 'text-[#FCA5A5]',
}

export default function Schedule() {
  const { channelId, channel } = useChannel()
  const navigate = useNavigate()
  const mutation = useApiMutation()
  const { data: items = [], isLoading } = useApi(`/api/schedule?channel_id=${channelId ?? ''}`, {
    enabled: !!channelId,
    refetchInterval: 12000,
  })
  const { data: slotData } = useApi('/api/schedule/slots', { refetchInterval: 30000 })
  const [tab, setTab] = useState('kanban')
  const [dragId, setDragId] = useState(null)
  const [overCol, setOverCol] = useState(null)
  const [selected, setSelected] = useState(null)

  const grouped = useMemo(() => {
    const map = Object.fromEntries(COLUMNS.map((c) => [c.id, []]))
    map.failed = []
    map.cancelled = []
    items.forEach((item) => {
      if (map[item.status]) map[item.status].push(item)
      else if (item.status === 'failed') map.failed.push(item)
      else map.cancelled.push(item)
    })
    return map
  }, [items])

  const stats = useMemo(
    () => ({
      pending: grouped.awaiting_approval.length,
      queued: grouped.queued.length,
      published: grouped.published.length,
      dead: grouped.dead_letter.length + grouped.failed.length,
      next: items.find((i) => ['queued', 'awaiting_approval'].includes(i.status) && (i.seconds_until ?? 1) >= 0),
    }),
    [grouped, items],
  )

  const move = (itemId, status) => {
    const labels = {
      awaiting_approval: 'Onaya alındı',
      queued: 'Kuyruğa alındı',
      uploading: 'Yükleme durumuna alındı',
      published: 'Yayında işaretlendi',
      dead_letter: 'Dead-letter kutusuna taşındı',
    }
    mutation.mutate({
      method: 'PATCH',
      path: `/api/schedule/${itemId}`,
      body: { status },
      successMessage: labels[status] || 'Güncellendi',
    })
  }

  const approve = (item) =>
    mutation.mutate({ path: `/api/schedule/${item.id}/approve`, successMessage: 'Onaylandı ve hemen yayınlandı' })

  const retry = (item) =>
    mutation.mutate({ path: `/api/schedule/${item.id}/retry`, successMessage: 'Yeniden deneme kuyruğa alındı' })

  const cancel = (item) =>
    mutation.mutate({ path: `/api/schedule/${item.id}/cancel`, successMessage: 'Kuyruk kaydı iptal edildi' })

  const backup = (item) =>
    mutation.mutate({ path: `/api/schedule/${item.id}/backup`, successMessage: 'Video yedek havuza taşındı' })

  const remove = (item) => {
    if (!window.confirm('Kuyruk kaydı silinsin mi?')) return
    mutation.mutate({ method: 'DELETE', path: `/api/schedule/${item.id}`, successMessage: 'Kayıt silindi' })
  }

  const setMode = (item, mode) =>
    mutation.mutate({
      method: 'PATCH',
      path: `/api/schedule/${item.id}`,
      body: { publish_mode: mode },
      successMessage: mode === 'auto' ? 'Otomatik yayına alındı' : 'Onay moduna alındı',
    })

  if (isLoading || !channel) return <PageSkeleton />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">YAYIN OPERASYONU</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Üretim Hattı <span className="text-zinc-600">/</span> <span className="text-acid">{items.length} iş</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · günlük limit {channel.daily_limit} · {stats.next ? `sıradaki ${fmtTime(stats.next.scheduled_for)}` : 'plan yok'}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={() => mutation.mutate({ path: '/api/analytics/sync', successMessage: 'Metrikler senkronize edildi' })}>
            Metrik Senkronu
          </Button>
          <Button size="sm" icon={Columns3} onClick={() => setTab('kanban')}>Kanban</Button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Onay Bekleyen" value={stats.pending} hint="Telegram köprüsünden de onaylanabilir" icon={Clock3} tone="amber" />
        <Stat label="Kuyruk" value={stats.queued} hint="Otomatik yayın motoru izliyor" icon={Send} tone="sky" />
        <Stat label="Yayında" value={stats.published} hint="Bu kanalda toplam" icon={CheckCircle2} />
        <Stat label="Dead-Letter" value={stats.dead} hint="3 denemeyi tüketti, müdahale gerekli" icon={AlertOctagon} tone="red" />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <Tabs
          tabs={[{ value: 'kanban', label: 'Kanban', icon: Columns3 }, { value: 'calendar', label: 'Yayın Takvimi', icon: CalendarClock }]}
          value={tab}
          onChange={setTab}
        />
        <p className="text-[10px] text-zinc-600">Kartı sürükleyip sütun değiştirerek durumu güncelleyin.</p>
      </div>

      {tab === 'kanban' ? (
        <div className="grid gap-3 lg:grid-cols-5">
          {COLUMNS.map((column) => {
            const list = grouped[column.id] || []
            const active = overCol === column.id
            return (
              <div
                key={column.id}
                onDragOver={(e) => { e.preventDefault(); setOverCol(column.id) }}
                onDragLeave={() => setOverCol((c) => (c === column.id ? null : c))}
                onDrop={(e) => {
                  e.preventDefault()
                  setOverCol(null)
                  if (dragId) move(dragId, column.id)
                  setDragId(null)
                }}
                className={cn(
                  'flex min-h-[320px] flex-col rounded-2xl border bg-[#0C0C0F]/60 transition',
                  active ? 'border-acid/40 bg-acid/[0.04]' : 'border-white/[0.07]',
                )}
              >
                <div className="flex items-center gap-2 border-b border-white/[0.06] px-3 py-2.5">
                  <column.icon size={13} className={TONE_TEXT[column.tone]} />
                  <p className="flex-1 text-[11px] font-semibold text-zinc-200">{column.label}</p>
                  <span className="mono rounded-full bg-white/[0.06] px-1.5 py-0.5 text-[9px] text-zinc-400">{list.length}</span>
                </div>
                <div className="flex-1 space-y-2 overflow-y-auto p-2">
                  {list.length === 0 && (
                    <p className="rounded-lg border border-dashed border-white/[0.07] p-3 text-center text-[10px] text-zinc-600">
                      {column.id === 'dead_letter' ? 'Hata yok' : 'Boş'}
                    </p>
                  )}
                  {list.map((item) => (
                    <div
                      key={item.id}
                      draggable
                      onDragStart={() => setDragId(item.id)}
                      onDragEnd={() => { setDragId(null); setOverCol(null) }}
                      onClick={() => setSelected(item)}
                      className={cn(
                        'cursor-grab rounded-xl border bg-[#111114] p-2.5 transition active:cursor-grabbing',
                        dragId === item.id ? 'opacity-40' : '',
                        item.status === 'dead_letter' || item.status === 'failed' ? 'border-crimson/25' : 'border-white/[0.08] hover:border-white/20',
                      )}
                    >
                      <div className="flex items-start gap-1.5">
                        <GripVertical size={12} className="mt-0.5 shrink-0 text-zinc-600" />
                        <div className="min-w-0 flex-1">
                          <p className="line-clamp-2 text-[11px] font-semibold leading-snug text-zinc-200">{item.video_title}</p>
                          <div className="mono mt-1 flex items-center gap-1.5 text-[9px] text-zinc-500">
                            <Clock3 size={9} />
                            {item.seconds_until !== null && item.seconds_until >= 0
                              ? `${countdown(item.scheduled_for)?.text || '—'} kaldı`
                              : fmtDateTime(item.scheduled_for)}
                          </div>
                          <div className="mt-1.5 flex flex-wrap items-center gap-1">
                            <Badge tone={item.publish_mode === 'auto' ? 'lime' : 'amber'}>
                              {item.publish_mode === 'auto' ? 'OTO' : 'ONAY'}
                            </Badge>
                            {item.critic_score !== undefined && item.critic_score !== null && (
                              <Badge tone="zinc">{Number(item.critic_score).toFixed(1)} puan</Badge>
                            )}
                            {item.retry_count > 0 && <Badge tone="red">{item.retry_count} deneme</Badge>}
                            {item.is_backup_pool && <Badge tone="zinc">yedek</Badge>}
                          </div>
                        </div>
                      </div>
                      {item.last_error && (
                        <p className="mt-1.5 line-clamp-2 rounded border border-crimson/20 bg-crimson/[0.06] px-1.5 py-1 text-[8.5px] leading-snug text-[#FCA5A5]">
                          {item.last_error}
                        </p>
                      )}
                      <div className="mt-2 flex items-center gap-1">
                        {(item.status === 'awaiting_approval' || item.status === 'failed' || item.status === 'dead_letter') && (
                          <Button
                            size="xs"
                            icon={Zap}
                            className="flex-1"
                            onClick={(e) => { e.stopPropagation(); approve(item) }}
                            loading={mutation.isPending}
                          >
                            {item.status === 'awaiting_approval' ? 'Onayla' : 'Hemen Yayınla'}
                          </Button>
                        )}
                        {item.status === 'dead_letter' && (
                          <Button size="xs" variant="secondary" icon={RotateCcw} onClick={(e) => { e.stopPropagation(); retry(item) }}>Retry</Button>
                        )}
                        <Button
                          size="xs"
                          variant="ghost"
                          icon={item.publish_mode === 'auto' ? Clock3 : PlayCircle}
                          title="Yayın modunu değiştir"
                          onClick={(e) => { e.stopPropagation(); setMode(item, item.publish_mode === 'auto' ? 'approval_required' : 'auto') }}
                        />
                        <Button size="xs" variant="ghost" icon={Archive} title="Yedek havuza at" onClick={(e) => { e.stopPropagation(); backup(item) }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-3">
          <Panel className="p-4 lg:col-span-2">
            <SectionHeader title="Günlük Yayın Slotları" subtitle="Sonraki 3 gün · UTC (TRT +3)" icon={CalendarClock} />
            <div className="mt-4 space-y-2">
              {(slotData?.slots || []).map((slot, i) => {
                const filled = slot.filled > 0
                return (
                  <div key={i} className={cn('flex items-center gap-3 rounded-xl border p-2.5', filled ? 'border-acid/20 bg-acid/[0.04]' : 'border-white/[0.07] bg-white/[0.02]')}>
                    <div className="mono w-24 text-[11px] text-zinc-300">{slot.label}</div>
                    <div className="flex-1">
                      <Progress value={filled ? 100 : 0} tone={slot.status === 'published' ? 'lime' : slot.status === 'empty' ? 'zinc' : 'amber'} />
                    </div>
                    <StatusBadge status={slot.status} />
                  </div>
                )
              })}
            </div>
          </Panel>
          <Panel className="p-4">
            <SectionHeader title="Yaklaşan Yayınlar" subtitle="Kuyruk sırası" icon={Send} />
            <div className="mt-3 space-y-2">
              {items.filter((i) => ['queued', 'awaiting_approval'].includes(i.status)).slice(0, 8).map((item) => (
                <button key={item.id} onClick={() => setSelected(item)} className="flex w-full items-center gap-2 rounded-lg border border-white/[0.07] bg-white/[0.02] p-2 text-left hover:border-white/15">
                  <div className="mono rounded bg-white/[0.05] px-1.5 py-0.5 text-[9px] text-acid">{fmtTime(item.scheduled_for)}</div>
                  <p className="min-w-0 flex-1 truncate text-[10.5px] text-zinc-300">{item.video_title}</p>
                  <StatusBadge status={item.status} />
                </button>
              ))}
              {items.filter((i) => ['queued', 'awaiting_approval'].includes(i.status)).length === 0 && (
                <EmptyState icon={CalendarClock} title="Kuyruk boş" description="Stüdyodan senaryo üretip kuyruğa gönderin." action={<Button size="sm" onClick={() => navigate('/studio')} icon={ArrowRight}>Stüdyo</Button>} />
              )}
            </div>
          </Panel>
        </div>
      )}

      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected?.video_title || 'Kuyruk kaydı'}
        subtitle={`${selected?.channel_name || ''} · ${selected?.slot_label || ''}`}
        footer={
          <>
            <Button variant="danger" size="sm" icon={Trash2} onClick={() => { remove(selected); setSelected(null) }}>Sil</Button>
            <Button variant="secondary" size="sm" icon={XCircle} onClick={() => { cancel(selected); setSelected(null) }}>İptal Et</Button>
            <Button size="sm" icon={Zap} onClick={() => { approve(selected); setSelected(null) }}>Hemen Yayınla</Button>
          </>
        }
      >
        {selected && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={selected.status} />
              <Badge tone={selected.publish_mode === 'auto' ? 'lime' : 'amber'}>{selected.publish_mode}</Badge>
              {selected.is_backup_pool && <Badge tone="zinc">yedek havuzda</Badge>}
            </div>
            <img src={`/api/videos/${selected.video_id}/preview`} alt="" className="mx-auto h-52 rounded-xl border border-white/10 object-cover" />
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <Info label="Planlanan" value={fmtDateTime(selected.scheduled_for)} />
              <Info label="Süre" value={fmtSec(selected.duration_sec)} />
              <Info label="Eleştirmen puanı" value={selected.critic_score ? Number(selected.critic_score).toFixed(1) : '—'} />
              <Info label="Deneme" value={`${selected.retry_count}/${selected.max_retries}`} />
              <Info label="Öncelik" value={selected.priority_order} />
              <Info label="Güncelleme" value={timeAgo(selected.updated_at)} />
            </div>
            {selected.script_id && (
              <Button variant="secondary" size="sm" className="w-full" icon={ArrowRight} onClick={() => navigate(`/studio?script=${selected.script_id}`)}>
                Senaryoyu stüdyoda aç
              </Button>
            )}
            {selected.last_error && (
              <p className="rounded-lg border border-crimson/25 bg-crimson/[0.07] p-2.5 text-[10px] leading-relaxed text-[#FCA5A5]">{selected.last_error}</p>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}

function Info({ label, value }) {
  return (
    <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2">
      <p className="text-[9px] uppercase tracking-wider text-zinc-500">{label}</p>
      <p className="mono mt-0.5 text-[11px] font-semibold text-zinc-200">{value ?? '—'}</p>
    </div>
  )
}
