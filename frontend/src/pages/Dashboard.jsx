import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Activity, ArrowRight, CalendarClock, ChartNoAxesCombined, CircleDollarSign, Clock3,
  Film, Gauge, Layers, Radar, RefreshCw, ShieldAlert, ShieldCheck, Sparkles, Target,
  TrendingUp, Users, Zap, Play, Archive,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, ScoreRing,
  SectionHeader, Sparkline, Stat, StatLine, StatusBadge, Toggle, cn,
} from '../components/ui'
import { countdown, fmtCompact, fmtInt, fmtMoney, fmtPct, platformLabel, timeAgo } from '../lib/format'

function useTick(interval = 1000) {
  const [, setTick] = useState(0)
  useEffect(() => {
    const timer = setInterval(() => setTick((t) => t + 1), interval)
    return () => clearInterval(timer)
  }, [interval])
}

const PIPELINE_STEPS = [
  { key: 'idea', label: 'Fikir', color: 'bg-zinc-500' },
  { key: 'draft', label: 'Senaryo', color: 'bg-amber' },
  { key: 'critic_approved', label: 'Eleştirmen', color: 'bg-sky-400' },
  { key: 'ready', label: 'Render / Hazır', color: 'bg-acid' },
  { key: 'archived', label: 'Arşiv', color: 'bg-zinc-700' },
]

export default function Dashboard() {
  const { channelId, channel } = useChannel()
  const navigate = useNavigate()
  const { data, isLoading } = useApi(`/api/dashboard?channel_id=${channelId ?? ''}`, { enabled: !!channelId, refetchInterval: 30000 })
  const mutation = useApiMutation()
  const [batchOpen, setBatchOpen] = useState(false)
  const [batchCount, setBatchCount] = useState(14)
  const [autoSchedule, setAutoSchedule] = useState(true)
  useTick(1000)

  const next = data?.next_publish
  const nextDate = useMemo(() => {
    if (!next?.scheduled_for) return null
    const raw = next.scheduled_for
    return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(raw) ? raw : `${raw}Z`)
  }, [next])
  const remaining = countdown(nextDate)
  const kpis = data?.kpis
  const health = kpis?.shadowban_risk_score ?? 0
  const healthTone = health >= 60 ? 'red' : health >= 35 ? 'amber' : 'lime'

  const runBatch = () => {
    mutation.mutate(
      { path: '/api/scripts/batch', body: { count: batchCount, auto_schedule: autoSchedule, channel_id: channelId }, successMessage: `${batchCount} bölüm üretildi ve kuyruğa eklendi` },
      { onSuccess: () => setBatchOpen(false) },
    )
  }

  if (isLoading || !data) return <PageSkeleton />

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">CANLI KOMUTA</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            {channel?.name || 'RoachLab'} <span className="text-zinc-600">/</span>{' '}
            <span className="text-acid">yayın nabzı</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">
            {platformLabel(channel?.platform)} · {channel?.handle} · Günlük limit {channel?.daily_limit}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={() => mutation.mutate({ path: '/api/analytics/sync', successMessage: 'Metrikler senkronize edildi' })} loading={mutation.isPending}>
            Metrik Senkronu
          </Button>
          <Button variant="secondary" size="sm" icon={Radar} onClick={() => mutation.mutate({ path: '/api/radar/scan', successMessage: 'Radar tarandı' })}>
            Radar Tara
          </Button>
          <Button size="sm" icon={Layers} onClick={() => setBatchOpen(true)}>Toplu Üretim</Button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Toplam İzlenme" value={fmtCompact(kpis.total_views)} hint={`${fmtInt(kpis.total_likes)} beğeni · ${fmtInt(kpis.total_comments)} yorum`} icon={ChartNoAxesCombined} />
        <Stat label="Yayında" value={fmtInt(kpis.published_total)} hint={`Bu hafta ${kpis.published_week} yayın · ${kpis.backlog} kuyrukta`} icon={Film} tone="sky" />
        <Stat label="Eleştirmen Ortalaması" value={Number(kpis.avg_critic).toFixed(1)} hint={`${fmtPct(kpis.avg_completion)} ortalama tamamlanma`} icon={Target} tone={kpis.avg_critic >= 8 ? 'lime' : 'amber'} />
        <Stat label="ROI" value={`${kpis.roi_multiple}x`} hint={`${fmtMoney(kpis.estimated_revenue_usd)} gelir / ${fmtMoney(kpis.total_cost_usd, 3)} maliyet`} icon={CircleDollarSign} tone={kpis.roi_multiple >= 1 ? 'lime' : 'amber'} />
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="relative overflow-hidden p-5 xl:col-span-5">
          <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-acid/10 blur-3xl" />
          <div className="relative">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <CalendarClock size={14} className="text-acid" />
                <p className="label-xs">SIRADAKİ YAYIN</p>
              </div>
              {next ? <StatusBadge status={next.status} /> : <Badge tone="zinc">plan yok</Badge>}
            </div>
            {next ? (
              <>
                <p className="mt-4 font-display text-[19px] font-bold leading-snug text-zinc-100">{next.video_title}</p>
                <p className="mt-1 text-[11px] text-zinc-500">{next.channel_name} · {next.slot_label} · {platformLabel(next.platform)}</p>
                <div className="mono mt-4 flex items-end gap-2 text-acid">
                  <span className="text-[46px] font-bold leading-none tracking-tighter">
                    {remaining?.text || '00:00:00'}
                  </span>
                  <span className="pb-1.5 text-[10px] uppercase tracking-widest text-zinc-500">kaldı</span>
                </div>
                <div className="mt-2 flex items-center gap-2 text-[10px] text-zinc-500">
                  <Clock3 size={11} />
                  {nextDate ? nextDate.toLocaleString('tr-TR', { day: '2-digit', month: 'long', hour: '2-digit', minute: '2-digit' }) : '—'}
                  <span className="ml-auto mono">{next.publish_mode === 'auto' ? 'OTO' : 'ONAY'}</span>
                </div>
                <div className="mt-4 flex gap-2">
                  <Button size="sm" onClick={() => navigate('/schedule')} icon={ArrowRight}>Takvime git</Button>
                  <Button size="sm" variant="secondary" onClick={() => navigate('/media')} icon={Play}>Medyayı aç</Button>
                </div>
              </>
            ) : (
              <EmptyState
                icon={CalendarClock}
                title="Planlanmış yayın yok"
                description="Toplu üretim ile haftalık yayın paketini oluştur."
                action={<Button size="sm" icon={Layers} onClick={() => setBatchOpen(true)}>Toplu üretim</Button>}
              />
            )}
          </div>
        </Panel>

        <Panel className="p-5 xl:col-span-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <ShieldAlert size={14} className={health >= 35 ? 'text-amber' : 'text-acid'} />
              <p className="label-xs">SHADOWBAN KALKANI</p>
            </div>
            <Badge tone={healthTone} dot>{health >= 60 ? 'riskli' : health >= 35 ? 'izle' : 'güvenli'}</Badge>
          </div>
          <div className="mt-5 flex items-center gap-4">
            <div className="relative flex h-24 w-24 items-center justify-center">
              <svg viewBox="0 0 100 100" className="h-24 w-24 -rotate-90">
                <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,.07)" strokeWidth="8" />
                <circle
                  cx="50" cy="50" r="42" fill="none"
                  stroke={health >= 60 ? '#EF4444' : health >= 35 ? '#F59E0B' : '#A3E635'}
                  strokeWidth="8" strokeLinecap="round"
                  strokeDasharray={2 * Math.PI * 42}
                  strokeDashoffset={2 * Math.PI * 42 * (1 - Math.min(100, health) / 100)}
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="mono text-xl font-bold text-zinc-100">{Number(health).toFixed(0)}</span>
                <span className="text-[8px] uppercase tracking-wider text-zinc-500">risk</span>
              </div>
            </div>
            <div className="min-w-0 flex-1 space-y-2 text-[11px] text-zinc-500">
              <p className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-acid" /> Paylaşım hızı dengeli</p>
              <p className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-amber" /> Son 5 video izleniyor</p>
              <p className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-zinc-600" /> {kpis.dead_letters} dead-letter</p>
            </div>
          </div>
          <p className="mt-4 rounded-lg border border-white/[0.07] bg-white/[0.02] p-2.5 text-[10px] leading-relaxed text-zinc-500">
            {kpis.shadowban_warning || 'Ani düşüş yok. Compliance Guard riskli kelimeleri otomatik sansürlüyor.'}
          </p>
        </Panel>

        <Panel className="p-5 xl:col-span-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <TrendingUp size={14} className="text-acid" />
              <p className="label-xs">SON 7 GÜN İZLENME</p>
            </div>
            <Badge tone="lime">{fmtCompact(data.sparkline.reduce((a, b) => a + b.views, 0))}</Badge>
          </div>
          <div className="mt-4">
            <Sparkline data={data.sparkline} height={92} />
          </div>
          <div className="mono mt-1 flex justify-between text-[8.5px] text-zinc-600">
            {data.sparkline.map((d) => <span key={d.date}>{d.label}</span>)}
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2">
            <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2.5">
              <p className="text-[9px] text-zinc-500">1000 izlenme maliyeti</p>
              <p className="mono mt-1 text-sm font-semibold text-zinc-100">{fmtMoney(kpis.cost_per_1k_views, 3)}</p>
            </div>
            <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2.5">
              <p className="text-[9px] text-zinc-500">1000 izlenme geliri</p>
              <p className="mono mt-1 text-sm font-semibold text-acid">{fmtMoney(kpis.revenue_per_1k_views, 3)}</p>
            </div>
          </div>
        </Panel>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="p-5 xl:col-span-5">
          <SectionHeader
            title="Üretim Hattı"
            subtitle="Fikirden yayına içerik akışı"
            icon={Gauge}
            actions={<Button size="xs" variant="ghost" onClick={() => navigate('/studio')}>Stüdyo <ArrowRight size={12} /></Button>}
          />
          <div className="mt-4 space-y-3.5">
            {PIPELINE_STEPS.map((step) => {
              const value = kpis.pipeline[step.key] || 0
              const max = Math.max(1, ...Object.values(kpis.pipeline))
              return (
                <div key={step.key}>
                  <div className="mb-1.5 flex items-center justify-between text-[11px]">
                    <span className="text-zinc-400">{step.label}</span>
                    <span className="mono font-semibold text-zinc-200">{value}</span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                    <div className={cn('h-full rounded-full transition-all duration-700', step.color)} style={{ width: `${(value / max) * 100}%` }} />
                  </div>
                </div>
              )
            })}
          </div>
          <div className="mt-5 grid grid-cols-3 gap-2">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-2.5 text-center">
              <Archive size={13} className="mx-auto text-sky-300" />
              <p className="mono mt-1.5 text-base font-bold text-zinc-100">{{...kpis}.backup_pool ?? kpis.backup_pool}</p>
              <p className="text-[9px] text-zinc-500">yedek havuz</p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-2.5 text-center">
              <Sparkles size={13} className="mx-auto text-violet-300" />
              <p className="mono mt-1.5 text-base font-bold text-zinc-100">{kpis.winner_candidates}</p>
              <p className="text-[9px] text-zinc-500">kazanan aday</p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-2.5 text-center">
              <Users size={13} className="mx-auto text-amber" />
              <p className="mono mt-1.5 text-base font-bold text-zinc-100">{kpis.comments_mined}</p>
              <p className="text-[9px] text-zinc-500">yorum madenciliği</p>
            </div>
          </div>
        </Panel>

        <Panel className="p-5 xl:col-span-4">
          <SectionHeader title="Kanal Performansı" subtitle="Seçili kanal bazlı toplam" icon={Zap} />
          <div className="mt-4 space-y-3">
            {data.channel_stats.length === 0 && <p className="text-xs text-zinc-500">Henüz veri yok.</p>}
            {data.channel_stats.map((item) => {
              const max = Math.max(1, ...data.channel_stats.map((c) => c.views))
              return (
                <div key={item.channel_id}>
                  <div className="mb-1 flex items-center justify-between">
                    <span className={cn('text-[11px] font-medium', item.channel_id === channelId ? 'text-acid' : 'text-zinc-300')}>{item.name}</span>
                    <span className="mono text-[10px] text-zinc-400">{fmtCompact(item.views)}</span>
                  </div>
                  <Progress value={(item.views / max) * 100} tone={item.channel_id === channelId ? 'lime' : 'zinc'} />
                  <div className="mt-1 flex justify-between text-[9px] text-zinc-600">
                    <span>{item.videos} video</span>
                    <span className="mono">{fmtMoney(item.revenue)}</span>
                  </div>
                </div>
              )
            })}
          </div>
        </Panel>

        <Panel className="p-5 xl:col-span-3">
          <SectionHeader title="Hızlı Aksiyonlar" subtitle="Tek tıkla operasyon" icon={Zap} />
          <div className="mt-4 space-y-2">
            <button onClick={() => setBatchOpen(true)} className="group flex w-full items-center gap-3 rounded-xl border border-acid/20 bg-acid/[0.06] p-3 text-left transition hover:bg-acid/[0.1]">
              <div className="rounded-lg border border-acid/25 bg-acid/10 p-2 text-acid"><Layers size={15} /></div>
              <div className="flex-1">
                <p className="text-xs font-semibold text-zinc-100">Toplu Üretim</p>
                <p className="text-[10px] text-zinc-500">Haftalık 14 bölüm</p>
              </div>
              <ArrowRight size={13} className="text-acid/60 group-hover:text-acid" />
            </button>
            <button onClick={() => mutation.mutate({ path: '/api/radar/scan', successMessage: 'Radar tarandı' })} className="group flex w-full items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.025] p-3 text-left transition hover:bg-white/[0.05]">
              <div className="rounded-lg border border-amber/20 bg-amber/10 p-2 text-amber"><Radar size={15} /></div>
              <div className="flex-1">
                <p className="text-xs font-semibold text-zinc-100">Radar Taraması</p>
                <p className="text-[10px] text-zinc-500">Trend hijack fırsatları</p>
              </div>
              <ArrowRight size={13} className="text-zinc-600 group-hover:text-zinc-300" />
            </button>
            <button onClick={() => mutation.mutate({ path: '/api/analytics/sync', successMessage: 'Metrikler güncellendi' })} className="group flex w-full items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.025] p-3 text-left transition hover:bg-white/[0.05]">
              <div className="rounded-lg border border-sky-400/20 bg-sky-400/10 p-2 text-sky-300"><Activity size={15} /></div>
              <div className="flex-1">
                <p className="text-xs font-semibold text-zinc-100">Metrik Senkronu</p>
                <p className="text-[10px] text-zinc-500">Canlı öğrenme döngüsü</p>
              </div>
              <ArrowRight size={13} className="text-zinc-600 group-hover:text-zinc-300" />
            </button>
          </div>
          <Link to="/analytics" className="mt-3 flex items-center justify-center gap-1.5 rounded-xl border border-white/[0.08] py-2 text-[10.5px] font-semibold text-zinc-400 hover:text-acid">
            Öğrenme motorunu aç <ArrowRight size={12} />
          </Link>
        </Panel>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="xl:col-span-7">
          <div className="flex items-center justify-between px-5 pt-5">
            <SectionHeader title="Sıradaki Yayınlar" subtitle="Onay bekleyen ve otomatik kuyruk" icon={CalendarClock} />
            <Link to="/schedule" className="text-[10px] font-semibold text-acid hover:underline">Tümü</Link>
          </div>
          <div className="mt-3 divide-y divide-white/[0.05]">
            {data.upcoming.length === 0 && <p className="px-5 py-8 text-center text-xs text-zinc-500">Planlanmış yayın yok.</p>}
            {data.upcoming.map((item) => (
              <div key={item.id} className="flex items-center gap-3 px-5 py-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/[0.08] bg-white/[0.03] text-zinc-400">
                  <Film size={14} />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[12px] font-medium text-zinc-200">{item.video_title}</p>
                  <p className="mt-0.5 text-[10px] text-zinc-500">{item.channel_name} · {item.slot_label}</p>
                </div>
                <div className="text-right">
                  <StatusBadge status={item.status} />
                  <p className="mono mt-1 text-[9px] text-zinc-600">{timeAgo(item.scheduled_for)}</p>
                </div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel className="xl:col-span-5">
          <div className="flex items-center justify-between px-5 pt-5">
            <SectionHeader title="Son Aktiviteler" subtitle="Audit log akışı" icon={Activity} />
            <Link to="/settings" className="text-[10px] font-semibold text-acid hover:underline">Audit</Link>
          </div>
          <div className="mt-3 divide-y divide-white/[0.05]">
            {data.activity.slice(0, 6).map((log) => (
              <div key={log.id} className="flex items-start gap-2.5 px-5 py-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-acid/70" />
                <div className="min-w-0 flex-1">
                  <p className="mono truncate text-[10px] font-medium text-zinc-300">{log.action}</p>
                  <p className="line-clamp-2 text-[10px] leading-snug text-zinc-500">{log.detail}</p>
                </div>
                <span className="mono shrink-0 text-[8.5px] text-zinc-600">{timeAgo(log.created_at)}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <Modal
        open={batchOpen}
        onClose={() => setBatchOpen(false)}
        title="Toplu Üretim Fabrikası"
        subtitle="Tek tıkla haftalık senaryo + video + kuyruk paketi. Her bölüm Eleştirmen Ajan'dan geçer."
        footer={
          <>
            <Button variant="ghost" onClick={() => setBatchOpen(false)}>Vazgeç</Button>
            <Button onClick={runBatch} loading={mutation.isPending} icon={Layers}>{batchCount} bölüm üret</Button>
          </>
        }
      >
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-2">
            {[7, 14, 21].map((count) => (
              <button
                key={count}
                onClick={() => setBatchCount(count)}
                className={cn(
                  'rounded-xl border px-3 py-3 text-center transition',
                  batchCount === count ? 'border-acid/40 bg-acid/10' : 'border-white/10 bg-white/[0.03] hover:bg-white/[0.05]',
                )}
              >
                <p className={cn('mono text-xl font-bold', batchCount === count ? 'text-acid' : 'text-zinc-200')}>{count}</p>
                <p className="text-[9px] text-zinc-500">bölüm</p>
              </button>
            ))}
          </div>
          <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-3">
            <Toggle
              checked={autoSchedule}
              onChange={setAutoSchedule}
              label="Otomatik kuyruğa al"
              description={autoSchedule ? 'Yayın motoru slotlarda otomatik paylaşır.' : 'Onay bekleyen modda kalır.'}
            />
          </div>
          <div className="grid gap-2 text-[10.5px] text-zinc-500">
            <p className="flex items-center gap-2"><span className="text-acid">✓</span> Eleştirmen 8.0 altındaki senaryoları revize eder</p>
            <p className="flex items-center gap-2"><span className="text-acid">✓</span> Compliance Guard riskli kelimeleri sansürler</p>
            <p className="flex items-center gap-2"><span className="text-acid">✓</span> Günlük limit ve shadowban kalkanı uygulanır</p>
          </div>
          <Field label="Hedef kanal">
            <div className="input flex items-center justify-between">
              <span className="text-zinc-200">{channel?.name}</span>
              <Badge tone="zinc">{channel?.daily_limit}/gün</Badge>
            </div>
          </Field>
        </div>
      </Modal>
    </div>
  )
}
