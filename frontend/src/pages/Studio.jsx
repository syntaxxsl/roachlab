import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  AlertTriangle, Check, ChevronRight, Clapperboard, Eye, Flame, Gauge, Layers, Megaphone,
  MessageSquareQuote, Plus, RefreshCw, Save, ScanLine, ShieldCheck, Sparkles, Target,
  Timer, Wand2, Zap, Trash2, ArrowRight,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import SafeZonePreview from '../components/SafeZonePreview'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, ScoreRing,
  SectionHeader, StatusBadge, StatLine, Tabs, cn,
} from '../components/ui'
import { fmtDateTime, fmtInt, fmtSec, timeAgo } from '../lib/format'

const SHOT_COLORS = [
  { text: 'text-amber', bg: 'bg-amber', border: 'border-amber/30', soft: 'bg-amber/10' },
  { text: 'text-sky-300', bg: 'bg-sky-400', border: 'border-sky-400/30', soft: 'bg-sky-400/10' },
  { text: 'text-violet-300', bg: 'bg-violet-400', border: 'border-violet-400/30', soft: 'bg-violet-400/10' },
  { text: 'text-acid', bg: 'bg-acid', border: 'border-acid/30', soft: 'bg-acid/10' },
  { text: 'text-[#FCA5A5]', bg: 'bg-crimson', border: 'border-crimson/30', soft: 'bg-crimson/10' },
]

const STATUS_TABS = [
  { value: 'all', label: 'Tümü' },
  { value: 'idea', label: 'Fikir' },
  { value: 'draft', label: 'Senaryo' },
  { value: 'critic_approved', label: 'Onaylı' },
  { value: 'ready', label: 'Hazır' },
]

export default function Studio() {
  const { channelId, channel } = useChannel()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const mutation = useApiMutation()
  const { data: scripts = [], isLoading } = useApi(`/api/scripts?channel_id=${channelId ?? ''}`, { enabled: !!channelId })
  const { data: universe } = useApi('/api/universe')
  const [tab, setTab] = useState('all')
  const [search, setSearch] = useState('')
  const [shotIndex, setShotIndex] = useState(0)
  const [shots, setShots] = useState([])
  const [hook, setHook] = useState('')
  const [dirty, setDirty] = useState(false)
  const [genOpen, setGenOpen] = useState(false)
  const [gen, setGen] = useState({ seed_input: '', series_id: '', pattern_slug: 'ton_kirilmasi', environment_id: '', target_duration_sec: 14 })

  const selectedId = Number(params.get('script')) || scripts[0]?.id
  const { data: detail } = useApi(`/api/scripts/${selectedId}`, { enabled: !!selectedId })

  useEffect(() => {
    if (!detail) return
    setShots(detail.shots_json || [])
    setHook(detail.hook_0_2s || '')
    setShotIndex(0)
    setDirty(false)
  }, [detail?.id, detail?.hook_0_2s])

  const filtered = useMemo(() => {
    return scripts.filter((s) => {
      const byTab = tab === 'all' || s.status === tab
      const bySearch = !search || s.title.toLowerCase().includes(search.toLowerCase())
      return byTab && bySearch
    })
  }, [scripts, tab, search])

  const totalWords = useMemo(
    () => shots.reduce((acc, s) => acc + String(s.dialogue || '').replace(/\(.*?\)/g, '').trim().split(/\s+/).filter(Boolean).length, 0),
    [shots],
  )
  const duration = detail?.target_duration_sec || 14
  const pace = duration ? totalWords / duration : 0
  const paceTone = pace > 4.6 ? 'red' : pace < 2.2 ? 'amber' : 'lime'

  const selectScript = (id) => {
    if (dirty && !window.confirm('Kaydedilmemiş değişiklikler var. Yine de geç?')) return
    const next = new URLSearchParams(params)
    next.set('script', String(id))
    setParams(next)
  }

  const updateShot = (index, key, value) => {
    setShots((prev) => prev.map((s, i) => (i === index ? { ...s, [key]: value } : s)))
    setDirty(true)
  }

  const save = () => {
    mutation.mutate(
      {
        method: 'PATCH',
        path: `/api/scripts/${selectedId}`,
        body: { shots_json: shots, hook_0_2s: hook },
        successMessage: 'Storyboard kaydedildi',
      },
      { onSuccess: () => setDirty(false) },
    )
  }

  const runCritique = () =>
    mutation.mutate({ path: `/api/scripts/${selectedId}/critique?auto_revise=true`, successMessage: 'Eleştirmen ajanı çalıştı' })

  const sharpen = () =>
    mutation.mutate(
      { path: `/api/scripts/${selectedId}/hooks`, body: { count: 3 }, successMessage: '3 keskin kanca önerildi' },
      { onSuccess: (res) => res?.data?.hooks?.[0] && setHook(res.data.hooks[0].hook) },
    )

  const applyHook = (index) => {
    mutation.mutate(
      { method: 'POST', path: `/api/scripts/${selectedId}/hooks/apply?index=${index}`, successMessage: 'Kanca uygulandı' },
    )
  }

  const scan = () =>
    mutation.mutate({ path: `/api/scripts/${selectedId}/compliance`, successMessage: 'Compliance taraması tamamlandı' })

  const produce = (publishMode = 'approval_required') =>
    mutation.mutate({
      path: `/api/scripts/${selectedId}/produce?render=true&schedule=true&publish_mode=${publishMode}`,
      successMessage: 'Render başlatıldı, video kuyruğa eklendi',
    })

  const generate = () => {
    mutation.mutate(
      {
        path: '/api/scripts/generate',
        body: {
          channel_id: channelId,
          series_id: gen.series_id ? Number(gen.series_id) : null,
          pattern_slug: gen.pattern_slug,
          environment_id: gen.environment_id ? Number(gen.environment_id) : null,
          seed_input: gen.seed_input,
          target_duration_sec: Number(gen.target_duration_sec),
          auto_critic: true,
        },
        successMessage: 'Yeni senaryo üretildi',
      },
      {
        onSuccess: (res) => {
          setGenOpen(false)
          if (res?.data?.id) {
            const next = new URLSearchParams(params)
            next.set('script', String(res.data.id))
            setParams(next)
          }
        },
      },
    )
  }

  if (isLoading || !channel) return <PageSkeleton />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">SENARYO FABRİKASI</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Storyboard <span className="text-zinc-600">/</span> <span className="text-acid">eleştirmen onayı</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · {scripts.length} senaryo · ortalama temp {duration} sn kurgu</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={Layers} onClick={() => navigate('/schedule')}>Hattı gör</Button>
          <Button size="sm" icon={Plus} onClick={() => setGenOpen(true)}>Yeni senaryo</Button>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        {/* senaryo listesi */}
        <Panel className="flex max-h-[calc(100vh-190px)] flex-col overflow-hidden xl:col-span-3">
          <div className="space-y-2 border-b border-white/[0.07] p-3">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Senaryo ara…"
              className="input h-9 text-xs"
            />
            <Tabs
              tabs={STATUS_TABS.map((t) => ({ ...t, count: t.value === 'all' ? scripts.length : scripts.filter((s) => s.status === t.value).length }))}
              value={tab}
              onChange={setTab}
              className="border-0 bg-transparent p-0"
            />
          </div>
          <div className="flex-1 overflow-y-auto p-2">
            {filtered.length === 0 && <p className="p-4 text-center text-xs text-zinc-500">Senaryo bulunamadı.</p>}
            {filtered.map((script) => {
              const active = script.id === selectedId
              return (
                <button
                  key={script.id}
                  onClick={() => selectScript(script.id)}
                  className={cn(
                    'mb-1.5 w-full rounded-xl border p-2.5 text-left transition',
                    active
                      ? 'border-acid/30 bg-acid/[0.08]'
                      : 'border-transparent hover:border-white/10 hover:bg-white/[0.03]',
                  )}
                >
                  <div className="flex items-start gap-2">
                    <span className={cn('mt-1 h-1.5 w-1.5 shrink-0 rounded-full', script.critic_score >= 8 ? 'bg-acid' : script.critic_score >= 6 ? 'bg-amber' : 'bg-zinc-600')} />
                    <div className="min-w-0 flex-1">
                      <p className={cn('truncate text-[12px] font-semibold', active ? 'text-acid' : 'text-zinc-200')}>{script.title}</p>
                      <p className="mt-0.5 truncate text-[10px] text-zinc-500">{script.pattern_name || 'Kalıp yok'} · {script.environment_name || 'Mekan yok'}</p>
                      <div className="mt-1.5 flex items-center gap-2">
                        <span className="mono text-[9px] text-zinc-400">{Number(script.critic_score || 0).toFixed(1)}</span>
                        <span className="h-1 w-1 rounded-full bg-zinc-700" />
                        <span className="text-[9px] text-zinc-600">{timeAgo(script.created_at)}</span>
                      </div>
                    </div>
                  </div>
                </button>
              )
            })}
          </div>
        </Panel>

        {/* storyboard */}
        <div className="space-y-4 xl:col-span-6">
          {!detail ? (
            <EmptyState icon={Clapperboard} title="Senaryo seç" description="Soldan bir senaryo seçin veya yeni üretin." />
          ) : (
            <>
              <Panel className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <StatusBadge status={detail.status} />
                      <StatusBadge status={detail.compliance_status} />
                      {detail.is_sponsored && <Badge tone="violet">Sponsorlu</Badge>}
                    </div>
                    <input
                      value={detail.title}
                      readOnly
                      className="mt-2 w-full bg-transparent font-display text-lg font-bold text-zinc-50 outline-none"
                    />
                    <p className="mt-1 text-[11px] text-zinc-500">
                      {detail.series_title || 'Tekil bölüm'} · {detail.lead_name || '—'} / {detail.foil_name || '—'} / {detail.third_name || '—'}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="secondary" icon={Save} onClick={save} disabled={!dirty} loading={mutation.isPending && dirty}>
                      {dirty ? 'Kaydet' : 'Kayıtlı'}
                    </Button>
                    <Button size="sm" onClick={runCritique} icon={Gauge} loading={mutation.isPending}>
                      Eleştirmen
                    </Button>
                  </div>
                </div>

                <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2">
                    <p className="text-[9px] uppercase tracking-wider text-zinc-500">Tempo</p>
                    <p className={cn('mono mt-1 text-sm font-bold', { red: 'text-[#FCA5A5]', amber: 'text-amber', lime: 'text-acid' }[paceTone])}>
                      {pace.toFixed(1)} <span className="text-[9px] font-normal text-zinc-500">kelime/sn</span>
                    </p>
                  </div>
                  <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2">
                    <p className="text-[9px] uppercase tracking-wider text-zinc-500">Kanca</p>
                    <p className="mono mt-1 text-sm font-bold text-zinc-100">{Number(detail.hook_sharpness_score || 0).toFixed(1)}/10</p>
                  </div>
                  <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2">
                    <p className="text-[9px] uppercase tracking-wider text-zinc-500">Süre</p>
                    <p className="mono mt-1 text-sm font-bold text-zinc-100">{detail.target_duration_sec}s</p>
                  </div>
                  <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-2">
                    <p className="text-[9px] uppercase tracking-wider text-zinc-500">Kelime</p>
                    <p className="mono mt-1 text-sm font-bold text-zinc-100">{fmtInt(totalWords)}</p>
                  </div>
                </div>

                <div className="mt-3 flex items-center gap-1">
                  {shots.map((shot, i) => {
                    const flex = Math.max(1, (shot.end_sec || 2) - (shot.start_sec || 0))
                    const color = SHOT_COLORS[i % SHOT_COLORS.length]
                    return (
                      <button
                        key={i}
                        onClick={() => setShotIndex(i)}
                        style={{ flex }}
                        className={cn(
                          'group relative h-7 overflow-hidden rounded-md border text-[8px] font-bold transition',
                          color.border,
                          shotIndex === i ? color.bg + ' text-obsidian' : color.soft + ' ' + color.text,
                        )}
                        title={shot.label || `${shot.start_sec}-${shot.end_sec}s`}
                      >
                        {shot.start_sec}–{shot.end_sec}s
                      </button>
                    )
                  })}
                </div>
              </Panel>

              <Panel className="p-4">
                <SectionHeader
                  title="Kare Kare Storyboard"
                  subtitle="Diyalog, kamera ve aksiyonu düzenle · kurgu ritmi 0–14s"
                  icon={Clapperboard}
                  actions={<Badge tone="zinc">{shots.length} kare</Badge>}
                />
                <div className="mt-3 space-y-2.5">
                  {shots.map((shot, i) => {
                    const color = SHOT_COLORS[i % SHOT_COLORS.length]
                    const active = shotIndex === i
                    return (
                      <div
                        key={i}
                        onFocus={() => setShotIndex(i)}
                        onClick={() => setShotIndex(i)}
                        className={cn(
                          'rounded-xl border p-3 transition',
                          active ? color.border + ' ' + color.soft : 'border-white/[0.07] bg-white/[0.02]',
                        )}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className={cn('mono rounded-md px-1.5 py-0.5 text-[10px] font-bold', active ? color.bg + ' text-obsidian' : 'bg-white/[0.06] ' + color.text)}>
                              {shot.start_sec}–{shot.end_sec}s
                            </span>
                            <span className="text-[10px] text-zinc-500">{shot.speaker || shot.character}</span>
                            <span className="text-[10px] text-zinc-600">·</span>
                            <span className="truncate text-[10px] text-zinc-500">{shot.camera}</span>
                          </div>
                          {shot.sfx && <Badge tone="zinc">{shot.sfx}</Badge>}
                        </div>
                        <input
                          value={shot.dialogue || ''}
                          onChange={(e) => updateShot(i, 'dialogue', e.target.value)}
                          placeholder="Diyalog / altyazı…"
                          className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#0C0C0E] px-2.5 py-1.5 text-[12px] font-medium text-zinc-100 outline-none focus:border-acid/40"
                        />
                        <input
                          value={shot.action || ''}
                          onChange={(e) => updateShot(i, 'action', e.target.value)}
                          placeholder="Aksiyon / kamera notu…"
                          className="mt-1.5 w-full rounded-lg border border-white/[0.06] bg-transparent px-2.5 py-1.5 text-[10.5px] text-zinc-400 outline-none focus:border-acid/30"
                        />
                      </div>
                    )
                  })}
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  <Field label="SFX Zaman Çizelgesi">
                    <div className="space-y-1.5">
                      {(detail.sfx_timeline_json || []).map((sfx, i) => (
                        <div key={i} className="flex items-center gap-2 rounded-lg border border-white/[0.06] bg-white/[0.02] px-2 py-1.5">
                          <span className="mono w-10 text-[9px] text-acid">{Number(sfx.at_sec).toFixed(1)}s</span>
                          <span className="flex-1 truncate text-[10px] text-zinc-300">{sfx.label || sfx.name}</span>
                          <span className="text-[8px] uppercase tracking-wider text-zinc-600">{sfx.layer}</span>
                        </div>
                      ))}
                    </div>
                  </Field>
                  <Field label="Açıklama Varyantları">
                    <div className="space-y-1.5">
                      {(detail.caption_variants_json || []).map((cap, i) => (
                        <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] px-2 py-1.5">
                          <p className="text-[10px] text-zinc-300">{cap.text}</p>
                          <p className="mt-0.5 text-[8px] uppercase tracking-wider text-zinc-600">{cap.angle}</p>
                        </div>
                      ))}
                    </div>
                  </Field>
                </div>

                {detail.interactive_poll_question && (
                  <div className="mt-3 flex items-center gap-2 rounded-xl border border-violet-400/20 bg-violet-400/[0.06] px-3 py-2">
                    <MessageSquareQuote size={13} className="text-violet-300" />
                    <p className="flex-1 text-[11px] text-zinc-300">{detail.interactive_poll_question}</p>
                    <Badge tone="violet">anket</Badge>
                  </div>
                )}
              </Panel>
            </>
          )}
        </div>

        {/* sağ panel */}
        <div className="space-y-4 xl:col-span-3">
          {detail && (
            <>
              <Panel className="p-4">
                <div className="flex items-center justify-between">
                  <p className="label-xs">ELEŞTİRMEN AJANI</p>
                  <Badge tone={detail.critic_score >= 8 ? 'lime' : detail.critic_score >= 6 ? 'amber' : 'red'} dot>
                    {detail.critic_score >= 8 ? 'onaylı' : 'revizyon'}
                  </Badge>
                </div>
                <div className="mt-3 flex items-center gap-4">
                  <ScoreRing score={detail.critic_score} size={78} label="Puan" />
                  <div className="flex-1 space-y-2">
                    <div>
                      <div className="mb-1 flex justify-between text-[10px]">
                        <span className="text-zinc-500">Kanca keskinliği</span>
                        <span className="mono text-zinc-200">{Number(detail.hook_sharpness_score).toFixed(1)}</span>
                      </div>
                      <Progress value={detail.hook_sharpness_score * 10} tone={detail.hook_sharpness_score >= 8 ? 'lime' : 'amber'} />
                    </div>
                    <div>
                      <div className="mb-1 flex justify-between text-[10px]">
                        <span className="text-zinc-500">Tempo</span>
                        <span className="mono text-zinc-200">{pace.toFixed(1)}</span>
                      </div>
                      <Progress value={Math.min(100, pace * 20)} tone={paceTone === 'lime' ? 'lime' : paceTone} />
                    </div>
                  </div>
                </div>
                <p className="mt-3 rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 text-[10px] leading-relaxed text-zinc-400">
                  {detail.critic_feedback || 'Henüz eleştirmen çalışmadı. 8.0 altı puanlarda otomatik revize uygulanır.'}
                </p>
                <Button size="sm" variant="secondary" className="mt-2 w-full" icon={RefreshCw} onClick={runCritique} loading={mutation.isPending}>
                  Yeniden puanla
                </Button>
              </Panel>

              <Panel className="p-4">
                <div className="flex items-center justify-between">
                  <p className="label-xs">İLK 1.5 SN KANCA</p>
                  <Badge tone="lime">A/B</Badge>
                </div>
                <textarea
                  value={hook}
                  onChange={(e) => { setHook(e.target.value); setDirty(true) }}
                  rows={2}
                  className="mt-2 w-full resize-none rounded-lg border border-acid/20 bg-acid/[0.04] p-2 text-[11px] font-medium leading-snug text-zinc-100 outline-none focus:border-acid/50"
                />
                <div className="mt-2 space-y-1.5">
                  {(detail.hook_ab_variants_json || []).map((variant, i) => (
                    <button
                      key={i}
                      onClick={() => applyHook(i)}
                      className="group flex w-full items-start gap-2 rounded-lg border border-white/[0.08] bg-white/[0.02] p-2 text-left transition hover:border-acid/25 hover:bg-acid/[0.05]"
                    >
                      <span className="mono rounded bg-white/[0.06] px-1.5 py-0.5 text-[9px] font-bold text-acid">{variant.id || i + 1}</span>
                      <div className="min-w-0 flex-1">
                        <p className="text-[10px] leading-snug text-zinc-300">{variant.hook}</p>
                        <p className="mt-0.5 text-[8px] uppercase tracking-wider text-zinc-600">{variant.angle}</p>
                      </div>
                      <span className="mono text-[9px] text-zinc-400">{Number(variant.score).toFixed(1)}</span>
                    </button>
                  ))}
                </div>
                <Button size="sm" variant="outline" className="mt-2 w-full" icon={Wand2} onClick={sharpen} loading={mutation.isPending}>
                  3 keskin alternatif öner
                </Button>
              </Panel>

              <SafeZonePreview script={{ ...detail, shots_json: shots, hook_0_2s: hook }} shotIndex={Math.min(shotIndex, Math.max(0, shots.length - 1))} />

              <Panel className="p-4">
                <p className="label-xs">YAYINA HAZIRLA</p>
                <div className="mt-2 space-y-2">
                  <Button size="sm" className="w-full" icon={Zap} onClick={() => produce('approval_required')} loading={mutation.isPending}>
                    Render + Kuyruğa Gönder
                  </Button>
                  <Button size="sm" variant="secondary" className="w-full" icon={ScanLine} onClick={scan}>
                    Compliance Tara
                  </Button>
                  <Button size="sm" variant="ghost" className="w-full" icon={Eye} onClick={() => navigate('/media')}>
                    Medya stüdyosuna git
                  </Button>
                </div>
                {detail.compliance_notes && (
                  <p className="mt-2 flex items-start gap-1.5 rounded-lg border border-amber/20 bg-amber/[0.06] p-2 text-[10px] leading-snug text-amber">
                    <AlertTriangle size={11} className="mt-0.5 shrink-0" />
                    {detail.compliance_notes}
                  </p>
                )}
                <div className="mt-3 space-y-1 border-t border-white/[0.06] pt-2">
                  <StatLine label="Video sayısı" value={detail.video_count} />
                  <StatLine label="Lore bağlantısı" value={detail.lore_count} />
                  <StatLine label="Son güncelleme" value={timeAgo(detail.created_at)} />
                </div>
              </Panel>
            </>
          )}
        </div>
      </div>

      <Modal
        open={genOpen}
        onClose={() => setGenOpen(false)}
        title="Yeni Senaryo Üret"
        subtitle="Kalıp, seri ve mekan seçin; LLM + Eleştirmen Ajanı hattı devreye girer."
        footer={<><Button variant="ghost" onClick={() => setGenOpen(false)}>İptal</Button><Button icon={Sparkles} onClick={generate} loading={mutation.isPending}>Üret</Button></>}
      >
        <div className="space-y-3">
          <Field label="Tohum fikir" hint="Boş bırakırsan böcek dünyasından rastgele bir kriz seçilir.">
            <textarea
              value={gen.seed_input}
              onChange={(e) => setGen({ ...gen, seed_input: e.target.value })}
              rows={2}
              placeholder="Örn: Buzdolabı altında bulunan gizemli kırıntı kimin?"
              className="input resize-none text-xs"
            />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Mini seri">
              <select value={gen.series_id} onChange={(e) => setGen({ ...gen, series_id: e.target.value })} className="select text-xs">
                <option value="">Tekil bölüm</option>
                {(universe?.series || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
              </select>
            </Field>
            <Field label="Mizah kalıbı">
              <select value={gen.pattern_slug} onChange={(e) => setGen({ ...gen, pattern_slug: e.target.value })} className="select text-xs">
                {(universe?.patterns || []).map((p) => <option key={p.id} value={p.slug}>{p.name}</option>)}
              </select>
            </Field>
            <Field label="Mekan">
              <select value={gen.environment_id} onChange={(e) => setGen({ ...gen, environment_id: e.target.value })} className="select text-xs">
                <option value="">Otomatik</option>
                {(universe?.environments || []).map((env) => <option key={env.id} value={env.id}>{env.name}</option>)}
              </select>
            </Field>
            <Field label="Hedef süre">
              <select value={gen.target_duration_sec} onChange={(e) => setGen({ ...gen, target_duration_sec: e.target.value })} className="select text-xs">
                {[8, 10, 12, 14].map((d) => <option key={d} value={d}>{d} saniye</option>)}
              </select>
            </Field>
          </div>
        </div>
      </Modal>
    </div>
  )
}
