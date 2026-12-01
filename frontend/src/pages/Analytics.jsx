import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity, ArrowDownRight, ArrowUpRight, BarChart3, CircleDollarSign, Copy, Flame,
  Globe2, Heart, LineChart, MessageCircle, MessageSquareQuote, Repeat2, Rocket, Sparkles,
  Target, ThumbsUp, TrendingUp, Trophy, Zap,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, SectionHeader,
  Sparkline, Stat, StatLine, Tabs, cn,
} from '../components/ui'
import { fmtCompact, fmtInt, fmtMoney, fmtPct, fmtSec, tagLabel, timeAgo } from '../lib/format'

const WINDOW_TABS = [
  { value: '1h', label: '1 saat' },
  { value: '6h', label: '6 saat' },
  { value: '24h', label: '24 saat' },
  { value: '72h', label: '72 saat' },
]

const MODES = [
  { value: 'sequel', label: 'Devam Bölümü', icon: Repeat2, description: 'Aynı seride yeni bölüm üret' },
  { value: 'reply', label: 'Yorum Yanıtı', icon: MessageCircle, description: 'En beğenilen yoruma video cevap' },
  { value: 'localize', label: 'Kültürel Çeviri', icon: Globe2, description: 'Global kanal için uyarla' },
]

const TAG_TONES = {
  funny_quote: 'lime', debate: 'amber', series_request: 'violet', poll_vote: 'sky', critique: 'red',
}

export default function Analytics() {
  const { channelId, channel } = useChannel()
  const navigate = useNavigate()
  const { data, isLoading } = useApi(`/api/analytics?channel_id=${channelId ?? ''}`, {
    enabled: !!channelId,
    refetchInterval: 30000,
  })
  const mutation = useApiMutation()
  const [windowKey, setWindowKey] = useState('6h')
  const [winnerOpen, setWinnerOpen] = useState(null)
  const [mode, setMode] = useState('sequel')
  const [commentId, setCommentId] = useState('')
  const [targetChannel, setTargetChannel] = useState('')

  const win = useMemo(() => data?.windows?.find((w) => w.window === windowKey), [data, windowKey])
  const maxHeat = useMemo(() => Math.max(1, ...(data?.heatmap || []).map((c) => c.value)), [data])
  const hours = useMemo(() => [...new Set((data?.heatmap || []).map((c) => c.hour))], [data])
  const days = useMemo(() => [...new Set((data?.heatmap || []).map((c) => c.day))], [data])

  const runWinner = () => {
    mutation.mutate(
      {
        path: '/api/analytics/winner-multiplier',
        body: {
          video_id: winnerOpen.video_id,
          mode,
          comment_id: commentId ? Number(commentId) : null,
          target_channel_id: targetChannel ? Number(targetChannel) : null,
        },
        successMessage: 'Kazanan içerik çoğaltıldı',
      },
      {
        onSuccess: (res) => {
          setWinnerOpen(null)
          if (res?.data?.script?.id) navigate(`/studio?script=${res.data.script.id}`)
        },
      },
    )
  }

  const retag = (comment, tag) =>
    mutation.mutate({ method: 'PATCH', path: `/api/analytics/comments/${comment.id}?tag=${tag}`, successMessage: 'Yorum etiketi güncellendi' })

  if (isLoading || !data || !channel) return <PageSkeleton />

  const commentsForWinner = (data.comments || []).filter((c) => !winnerOpen || c.video_id === winnerOpen.video_id)

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">ÖĞRENME DÖNGÜSÜ</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Algoritma <span className="text-zinc-600">/</span> <span className="text-acid">ROI & tutunma</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · {fmtCompact(data.roi.total_views)} izlenme · {fmtMoney(data.roi.total_revenue_usd)} tahmini gelir</p>
        </div>
        <Button variant="secondary" size="sm" icon={Zap} onClick={() => mutation.mutate({ path: '/api/analytics/sync', successMessage: 'Metrikler senkronize edildi' })}>
          Canlı Metrik Senkronu
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <Tabs tabs={WINDOW_TABS.map((w) => ({ ...w, count: data.windows.find((x) => x.window === w.value)?.videos }))} value={windowKey} onChange={setWindowKey} />
        <Badge tone="lime" dot>son senkron {timeAgo(new Date(Date.now() - 60000))}</Badge>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <Stat label={`${windowKey} İzlenme`} value={fmtCompact(win?.views)} hint={`${win?.videos || 0} video · ${fmtCompact(win?.likes)} beğeni`} icon={Activity} />
        <Stat label="Ort. Tamamlanma" value={fmtPct(win?.avg_completion)} hint={`${fmtCompact(win?.comments)} yorum · ${fmtCompact(win?.shares)} paylaşım`} icon={Target} tone={win?.avg_completion >= 55 ? 'lime' : 'amber'} />
        <Stat label="Momentum" value={`${Number(win?.avg_momentum || 0).toFixed(2)}x`} hint="2x+ kazanan adayı sayılır" icon={TrendingUp} tone={(win?.avg_momentum || 0) >= 2 ? 'lime' : 'zinc'} />
        <Stat label="1000 İzlenme Maliyeti" value={fmtMoney(data.roi.cost_per_1k, 3)} hint={`toplam ${fmtMoney(data.roi.total_cost_usd, 3)}`} icon={CircleDollarSign} tone="amber" />
        <Stat label="ROI" value={`${data.roi.roi_multiple}x`} hint={`${fmtMoney(data.roi.revenue_per_1k, 3)} / 1000 izlenme`} icon={Rocket} tone={data.roi.roi_multiple >= 1 ? 'lime' : 'amber'} />
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="p-5 xl:col-span-7">
          <SectionHeader
            title="Gün × Saat Isı Haritası"
            subtitle="Hangi dilimde yayınlamak izlenmeyi maksimize ediyor"
            icon={Flame}
            actions={<Badge tone="lime">Zirve: {data.heatmap_peak?.day} {String(data.heatmap_peak?.hour).padStart(2, '0')}:00</Badge>}
          />
          <div className="mt-4 overflow-x-auto">
            <div className="min-w-[420px]">
              <div className="mb-1 grid grid-cols-[36px_repeat(8,1fr)] gap-1">
                <span />
                {hours.map((h) => <span key={h} className="mono text-center text-[8.5px] text-zinc-600">{String(h).padStart(2, '0')}</span>)}
              </div>
              {days.map((day, d) => (
                <div key={day} className="mb-1 grid grid-cols-[36px_repeat(8,1fr)] items-center gap-1">
                  <span className="text-[9px] font-semibold text-zinc-500">{day}</span>
                  {hours.map((hour) => {
                    const cell = data.heatmap.find((c) => c.day_index === d && c.hour === hour)
                    const intensity = cell ? cell.value / maxHeat : 0
                    const peak = data.heatmap_peak && cell && data.heatmap_peak.day_index === d && data.heatmap_peak.hour === hour
                    return (
                      <div
                        key={hour}
                        title={`${day} ${hour}:00 · ${fmtCompact(cell?.value || 0)}`}
                        className={cn('group relative h-8 rounded-md border transition hover:scale-[1.04]', peak ? 'border-acid' : 'border-white/[0.05]')}
                        style={{ background: `rgba(163,230,53,${0.06 + intensity * 0.75})` }}
                      >
                        {peak && <span className="absolute right-1 top-1 h-1 w-1 rounded-full bg-acid shadow-[0_0_8px_#A3E635]" />}
                      </div>
                    )
                  })}
                </div>
              ))}
            </div>
          </div>
          <div className="mt-3 flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <span className="text-[9px] text-zinc-600">düşük</span>
              {[0.12, 0.3, 0.48, 0.66, 0.84].map((o) => <span key={o} className="h-2.5 w-4 rounded-sm" style={{ background: `rgba(163,230,53,${o})` }} />)}
              <span className="text-[9px] text-zinc-600">yüksek</span>
            </div>
            <span className="text-[9px] text-zinc-600">Sinyaller yayın hacmine göre modellenir</span>
          </div>
        </Panel>

        <Panel className="p-5 xl:col-span-5">
          <SectionHeader title="Günlük İzlenme" subtitle="Son 7 gün" icon={LineChart} actions={<Badge tone="lime">{fmtCompact(data.daily_views.reduce((a, b) => a + b.views, 0))}</Badge>} />
          <div className="mt-4"><Sparkline data={data.daily_views} height={120} /></div>
          <div className="mono mt-1 flex justify-between text-[8.5px] text-zinc-600">
            {data.daily_views.map((d) => <span key={d.date}>{d.label}</span>)}
          </div>
          <div className="mt-4 grid grid-cols-2 gap-2">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <p className="text-[9px] uppercase tracking-wider text-zinc-500">Ortalama CPM</p>
              <p className="mono mt-1 text-lg font-bold text-zinc-100">{fmtMoney(data.roi.avg_cpm, 3)}</p>
            </div>
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <p className="text-[9px] uppercase tracking-wider text-zinc-500">Kazanan aday</p>
              <p className="mono mt-1 text-lg font-bold text-acid">{data.winners.length}</p>
            </div>
          </div>
        </Panel>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="p-5 xl:col-span-7">
          <SectionHeader title="Düşüş Anı (Retention Drop)" subtitle="İzleyicinin kaçtığı saniye ve nedeni" icon={ArrowDownRight} />
          <div className="mt-4 space-y-2">
            {data.retention.length === 0 && <p className="text-xs text-zinc-500">Metrik yok.</p>}
            {data.retention.slice(0, 8).map((item) => (
              <div key={item.video_id} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="min-w-0 flex-1 truncate text-[11.5px] font-semibold text-zinc-200">{item.title}</p>
                  <div className="flex items-center gap-1.5">
                    <Badge tone={item.retention_drop_second <= 2.5 ? 'red' : item.retention_drop_second <= 7 ? 'amber' : 'lime'}>
                      {fmtSec(item.retention_drop_second)} düşüş
                    </Badge>
                  </div>
                </div>
                <div className="mt-2 grid grid-cols-3 gap-2 text-[9px] text-zinc-500">
                  <span>Tamamlanma <b className="mono text-zinc-300">{fmtPct(item.completion_rate)}</b></span>
                  <span>Loop <b className="mono text-zinc-300">{fmtPct(item.loop_rate)}</b></span>
                  <span>İzlenme <b className="mono text-zinc-300">{fmtCompact(item.views)}</b></span>
                </div>
                <p className="mt-1.5 text-[10px] leading-snug text-amber">{item.insight}</p>
              </div>
            ))}
          </div>
        </Panel>

        <Panel className="p-5 xl:col-span-5">
          <SectionHeader title="A/B Kanca Kazananları" subtitle="En keskin ilk 1.5 saniye" icon={Trophy} />
          <div className="mt-4 space-y-2">
            {data.ab_tests.length === 0 && <p className="text-xs text-zinc-500">A/B kanca testi yok.</p>}
            {data.ab_tests.slice(0, 6).map((test) => (
              <button
                key={test.script_id}
                onClick={() => navigate(`/studio?script=${test.script_id}`)}
                className="w-full rounded-xl border border-white/[0.07] bg-white/[0.02] p-3 text-left transition hover:border-acid/25"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="min-w-0 flex-1 truncate text-[11px] font-semibold text-zinc-200">{test.title}</p>
                  <Badge tone="lime">+{test.uplift} puan</Badge>
                </div>
                <p className="mt-1.5 line-clamp-2 text-[10px] leading-snug text-zinc-400">“{test.winner?.hook}”</p>
                <div className="mt-1 flex items-center gap-2 text-[9px] text-zinc-600">
                  <span className="uppercase tracking-wider">{test.winner?.angle}</span>
                  <span>·</span>
                  <span>{test.variants.length} varyant</span>
                </div>
              </button>
            ))}
          </div>
        </Panel>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Panel className="p-5 xl:col-span-7">
          <SectionHeader title="Yorum Madenciliği & İzleyici Oylaması" subtitle="Beğeniye göre sıralı · etiket değiştirilebilir" icon={MessageSquareQuote} />
          <div className="mt-3 flex flex-wrap gap-1.5">
            {Object.entries(data.comment_tags).map(([tag, count]) => (
              <Badge key={tag} tone={TAG_TONES[tag] || 'zinc'}>{tagLabel(tag)} · {count}</Badge>
            ))}
          </div>
          <div className="mt-3 max-h-[380px] space-y-2 overflow-y-auto pr-1">
            {data.comments.length === 0 && <p className="text-xs text-zinc-500">Yorum yok.</p>}
            {data.comments.map((comment) => (
              <div key={comment.id} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-semibold text-acid">{comment.author_handle}</span>
                  <span className="mono flex items-center gap-1 text-[9px] text-zinc-500"><Heart size={9} />{fmtInt(comment.likes_count)}</span>
                </div>
                <p className="mt-1 text-[11px] leading-snug text-zinc-300">{comment.comment_text}</p>
                <div className="mt-1.5 flex items-center gap-1">
                  {['funny_quote', 'debate', 'series_request', 'poll_vote', 'critique'].map((tag) => (
                    <button
                      key={tag}
                      onClick={() => retag(comment, tag)}
                      className={cn(
                        'rounded-full border px-1.5 py-0.5 text-[8.5px] font-semibold transition',
                        comment.tag === tag ? 'border-acid/40 bg-acid/15 text-acid' : 'border-white/[0.08] text-zinc-500 hover:text-zinc-300',
                      )}
                    >
                      {tagLabel(tag)}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Panel>

        <div className="space-y-4 xl:col-span-5">
          <Panel className="p-5">
            <SectionHeader title="Kazananı Çoğalt" subtitle="6 saatte 2x+ ivme yakalayanlar" icon={Sparkles} />
            <div className="mt-3 space-y-2">
              {data.winners.length === 0 && (
                <EmptyState icon={Trophy} title="Kazanan aday yok" description="Momentum 2x üzerine çıktığında burada listelenir." />
              )}
              {data.winners.map((winner) => (
                <div key={winner.video_id} className="rounded-xl border border-acid/20 bg-acid/[0.05] p-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-[11px] font-semibold text-zinc-100">{winner.title}</p>
                      <p className="mt-0.5 text-[9px] text-zinc-500">{winner.channel}</p>
                    </div>
                    <Badge tone="lime"><TrendingUp size={9} /> {Number(winner.momentum_score).toFixed(2)}x</Badge>
                  </div>
                  <div className="mono mt-2 flex items-center gap-3 text-[9px] text-zinc-400">
                    <span>{fmtCompact(winner.views)} izlenme</span>
                    <span>{fmtPct(winner.completion_rate)}</span>
                    <span>{fmtMoney(winner.estimated_revenue_usd)}</span>
                  </div>
                  <Button size="xs" className="mt-2 w-full" icon={Sparkles} onClick={() => { setWinnerOpen(winner); setMode('sequel'); setCommentId('') }}>
                    Çoğalt
                  </Button>
                </div>
              ))}
            </div>
          </Panel>

          <Panel className="p-5">
            <SectionHeader title="ROI Özeti" subtitle="Maliyet / gelir dengesi" icon={CircleDollarSign} />
            <div className="mt-2 divide-y divide-white/[0.05]">
              <StatLine label="Toplam izlenme" value={fmtCompact(data.roi.total_views)} />
              <StatLine label="Üretim maliyeti" value={fmtMoney(data.roi.total_cost_usd, 3)} tone="text-amber" />
              <StatLine label="Tahmini gelir" value={fmtMoney(data.roi.total_revenue_usd)} tone="text-acid" />
              <StatLine label="1000 izlenme maliyeti" value={fmtMoney(data.roi.cost_per_1k, 3)} />
              <StatLine label="1000 izlenme geliri" value={fmtMoney(data.roi.revenue_per_1k, 3)} tone="text-acid" />
              <StatLine label="ROI çarpanı" value={`${data.roi.roi_multiple}x`} />
            </div>
            <div className="mt-3">
              <div className="mb-1 flex justify-between text-[9px] text-zinc-500">
                <span>Gelir / maliyet</span>
                <span className="mono">{data.roi.roi_multiple}x</span>
              </div>
              <Progress value={Math.min(100, data.roi.roi_multiple * 50)} tone={data.roi.roi_multiple >= 1 ? 'lime' : 'amber'} />
            </div>
          </Panel>
        </div>
      </div>

      <Panel className="overflow-hidden">
        <div className="p-5 pb-0">
          <SectionHeader title="Video Bazlı Metrik Tablosu" subtitle="1h / 6h / 24h / 72h snapshot'ları" icon={BarChart3} />
        </div>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[720px] text-left">
            <thead>
              <tr className="border-y border-white/[0.06] bg-white/[0.02] text-[9px] uppercase tracking-wider text-zinc-500">
                <th className="px-5 py-2 font-semibold">Video</th>
                <th className="px-3 py-2 font-semibold">Kanal</th>
                {WINDOW_TABS.map((w) => <th key={w.value} className="px-3 py-2 text-right font-semibold">{w.label}</th>)}
                <th className="px-5 py-2 text-right font-semibold">Son</th>
              </tr>
            </thead>
            <tbody>
              {data.metrics_table.slice(0, 20).map((row) => (
                <tr key={row.video_id} className="border-b border-white/[0.04] text-[10.5px] hover:bg-white/[0.02]">
                  <td className="max-w-[220px] truncate px-5 py-2 text-zinc-200">{row.title}</td>
                  <td className="px-3 py-2 text-zinc-500">{row.channel}</td>
                  {WINDOW_TABS.map((w) => (
                    <td key={w.value} className="mono px-3 py-2 text-right text-zinc-300">
                      {row.windows[w.value] ? fmtCompact(row.windows[w.value].views) : '—'}
                    </td>
                  ))}
                  <td className="mono px-5 py-2 text-right text-acid">{row.latest ? fmtCompact(row.latest.views) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Modal
        open={!!winnerOpen}
        onClose={() => setWinnerOpen(null)}
        title="Kazananı Çoğalt"
        subtitle={winnerOpen?.title}
        footer={<><Button variant="ghost" onClick={() => setWinnerOpen(null)}>İptal</Button><Button icon={Sparkles} onClick={runWinner} loading={mutation.isPending}>Üret</Button></>}
      >
        <div className="space-y-3">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {MODES.map((item) => (
              <button
                key={item.value}
                onClick={() => setMode(item.value)}
                className={cn(
                  'rounded-xl border p-3 text-left transition',
                  mode === item.value ? 'border-acid/40 bg-acid/[0.08]' : 'border-white/[0.08] bg-white/[0.02] hover:border-white/15',
                )}
              >
                <item.icon size={15} className={mode === item.value ? 'text-acid' : 'text-zinc-400'} />
                <p className="mt-1.5 text-[11px] font-semibold text-zinc-100">{item.label}</p>
                <p className="mt-0.5 text-[9px] leading-snug text-zinc-500">{item.description}</p>
              </button>
            ))}
          </div>
          {mode === 'reply' && (
            <Field label="Yanıtlanacak yorum">
              <select value={commentId} onChange={(e) => setCommentId(e.target.value)} className="select text-xs">
                <option value="">En beğenilen yorum</option>
                {commentsForWinner.map((c) => (
                  <option key={c.id} value={c.id}>{c.author_handle}: {c.comment_text.slice(0, 50)}</option>
                ))}
              </select>
            </Field>
          )}
          {mode === 'localize' && (
            <Field label="Hedef kanal" hint="Global kanal için kültürel mizah çevirisi uygulanır.">
              <select value={targetChannel} onChange={(e) => setTargetChannel(e.target.value)} className="select text-xs">
                <option value="">Otomatik seç</option>
                {data && <ChannelOptions channelId={channelId} />}
              </select>
            </Field>
          )}
          <p className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2.5 text-[10px] leading-relaxed text-zinc-500">
            Üretilen senaryo Stüdyo'da açılır; Eleştirmen Ajanı otomatik çalışır.
          </p>
        </div>
      </Modal>
    </div>
  )
}

function ChannelOptions({ channelId }) {
  const { channels } = useChannel()
  return (
    <>
      {channels.filter((c) => c.id !== channelId).map((c) => (
        <option key={c.id} value={c.id}>{c.name}</option>
      ))}
    </>
  )
}
