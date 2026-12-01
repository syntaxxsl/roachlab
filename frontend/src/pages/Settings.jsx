import { useEffect, useMemo, useState } from 'react'
import {
  AlertTriangle, Bot, Check, Database, Download, Eye, EyeOff, HardDrive, KeyRound, LogOut, Pencil,
  Plus, Power, Radio, RefreshCw, Save, Send, Server, Settings2, ShieldAlert, ShieldCheck, Sparkles,
  Trash2, Users, Video, Volume2, Wallet, Wand2, History, Activity,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { downloadFile, useApi, useApiMutation } from '../lib/api'
import { useAuth } from '../lib/auth'
import { toast } from '../lib/toast'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, SectionHeader, Stat,
  StatLine, Tabs, Toggle, cn,
} from '../components/ui'
import { fmtCompact, fmtDateTime, fmtInt, timeAgo } from '../lib/format'

const TABS = [
  { value: 'channels', label: 'Kanallar', icon: Users },
  { value: 'keys', label: 'API Köprüleri', icon: KeyRound },
  { value: 'system', label: 'Sistem', icon: Settings2 },
  { value: 'security', label: 'Güvenlik', icon: ShieldCheck },
  { value: 'audit', label: 'Audit Log', icon: History },
]

const KEY_GROUPS = [
  {
    id: 'llm', title: 'LLM / Senaryo', icon: Sparkles,
    keys: [
      { key: 'openai_api_key', label: 'OpenAI API Anahtarı', secret: true, placeholder: 'sk-…' },
      { key: 'llm_model', label: 'Model', placeholder: 'gpt-4o-mini' },
    ],
  },
  {
    id: 'tts', title: 'TTS / Ses', icon: Volume2,
    keys: [{ key: 'elevenlabs_api_key', label: 'ElevenLabs API Anahtarı', secret: true, placeholder: 'xi-…' }],
  },
  {
    id: 'video', title: 'Video Render', icon: Video,
    keys: [
      { key: 'video_api_key', label: 'Video Sağlayıcı Anahtarı', secret: true, placeholder: 'rw-…' },
      { key: 'video_provider', label: 'Sağlayıcı', placeholder: 'simulated / runway / veo / kling' },
    ],
  },
  {
    id: 'tiktok', title: 'TikTok Yayın', icon: Radio,
    keys: [
      { key: 'tiktok_access_token', label: 'Access Token', secret: true, placeholder: 'act.…' },
      { key: 'tiktok_open_id', label: 'Open ID', placeholder: 'open_id' },
    ],
  },
  {
    id: 'telegram', title: 'Telegram Cep Komutanı', icon: Send,
    keys: [
      { key: 'telegram_bot_token', label: 'Bot Token', secret: true, placeholder: '123456:AA…' },
      { key: 'telegram_chat_id', label: 'Chat ID', placeholder: '-100…' },
    ],
  },
]

const newChannel = () => ({ name: '', language: 'tr', platform: 'tiktok', handle: '@roachlab', status: 'active', daily_limit: 6, brand_color: '#A3E635' })

export default function Settings() {
  const { channelId } = useChannel()
  const { session, signOut } = useAuth()
  const mutation = useApiMutation()
  const { data, isLoading } = useApi('/api/settings', { refetchInterval: 30000 })
  const { data: guard, refetch: refetchGuard } = useApi('/api/guard/status', { refetchInterval: 15000 })
  const [budgetInput, setBudgetInput] = useState('5.00')
  const [backingUp, setBackingUp] = useState(false)
  const [tab, setTab] = useState('channels')
  const [values, setValues] = useState({})
  const [revealed, setRevealed] = useState({})
  const [channelModal, setChannelModal] = useState(null)
  const [channelForm, setChannelForm] = useState(newChannel())
  const [telegramText, setTelegramText] = useState('🪳 RoachLab test bildirimi — hat çalışıyor.')
  const [resetOpen, setResetOpen] = useState(false)

  useEffect(() => {
    if (!data?.settings) return
    setValues(Object.fromEntries(data.settings.map((s) => [s.key, s.is_secret && s.has_value ? '••••••••' : s.value || ''])))
  }, [data])

  useEffect(() => {
    const budget = guard?.budget
    if (!budget) return
    setBudgetInput(budget.unlimited ? '0' : String(budget.cap_usd ?? 5))
  }, [guard?.budget?.cap_usd, guard?.budget?.unlimited])

  const groupedSettings = useMemo(() => {
    const map = Object.fromEntries((data?.settings || []).map((s) => [s.key, s]))
    return map
  }, [data])

  const saveSettings = (subset) => {
    const payload = subset ? Object.fromEntries(subset.map((k) => [k, values[k]])) : values
    mutation.mutate({ method: 'PUT', path: '/api/settings', body: { values: payload }, successMessage: 'Ayarlar kaydedildi' })
  }

  const saveChannel = () => {
    const body = {
      name: channelForm.name,
      language: channelForm.language,
      platform: channelForm.platform,
      handle: channelForm.handle,
      status: channelForm.status,
      daily_limit: Number(channelForm.daily_limit),
      brand_color: channelForm.brand_color,
    }
    if (channelModal?.id) {
      mutation.mutate({ method: 'PATCH', path: `/api/channels/${channelModal.id}`, body, successMessage: 'Kanal güncellendi' }, { onSuccess: () => setChannelModal(null) })
    } else {
      mutation.mutate({ path: '/api/channels', body, successMessage: 'Kanal oluşturuldu' }, { onSuccess: () => setChannelModal(null) })
    }
  }

  const removeChannel = (channel) => {
    if (!window.confirm(`"${channel.name}" kanalı silinsin mi? Bağlı videolar da silinir.`)) return
    mutation.mutate({ method: 'DELETE', path: `/api/channels/${channel.id}`, successMessage: 'Kanal silindi' })
  }

  const toggleKill = (next) => {
    mutation.mutate(
      {
        path: '/api/guard/kill-switch',
        body: { active: next },
        successMessage: next ? 'ACİL DURDURMA AKTİF — hat donduruldu' : 'Acil durdurma kaldırıldı',
      },
      { onSuccess: () => refetchGuard() },
    )
  }

  const saveBudget = () => {
    mutation.mutate(
      {
        method: 'PUT',
        path: '/api/guard/budget',
        body: { daily_budget_cap_usd: Math.max(0, Number(budgetInput) || 0) },
        successMessage: 'Günlük harcama limiti güncellendi',
      },
      { onSuccess: () => refetchGuard() },
    )
  }

  const downloadBackup = async () => {
    setBackingUp(true)
    try {
      const { filename } = await downloadFile('/api/settings/backup', 'roachlab-backup.db')
      toast(`Veritabanı yedeği indirildi: ${filename}`, 'success')
    } catch (error) {
      toast(error.message || 'Yedek indirilemedi', 'error')
    } finally {
      setBackingUp(false)
    }
  }

  const seed = (mode) => {
    if (mode === 'reset' && !window.confirm('Tüm veriler silinip Türkçe seed yeniden yüklenecek. Emin misiniz?')) return
    mutation.mutate({
      path: '/api/settings/seed',
      body: { mode, confirm: true },
      successMessage: mode === 'reset' ? 'Veritabanı sıfırlandı ve yeniden tohumlandı' : 'Seed verisi yüklendi',
    }, { onSuccess: () => setResetOpen(false) })
  }

  if (isLoading || !data) return <PageSkeleton />

  const serviceTone = (mode) => (mode === 'live' ? 'lime' : 'zinc')

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">KONTROL ODASI</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Sistem <span className="text-zinc-600">/</span> <span className="text-acid">köprüler & güvenlik</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">v{data.version} · {data.environment} · {data.database.engine}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={() => mutation.mutate({ path: '/api/analytics/sync', successMessage: 'Metrikler senkronize edildi' })}>Senkron</Button>
          <Button variant="secondary" size="sm" icon={Database} onClick={() => setResetOpen(true)}>Seed / Reset</Button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Senaryo" value={fmtInt(data.counts.scripts)} hint={`${data.counts.videos} video · ${data.counts.schedule_queue} kuyruk`} icon={Sparkles} />
        <Stat label="Metrik Kaydı" value={fmtInt(data.counts.tiktok_metrics)} hint={`${data.counts.comment_insights} yorum analizi`} icon={Activity} tone="sky" />
        <Stat label="Veritabanı" value={data.database.size_bytes ? `${(data.database.size_bytes / 1024).toFixed(0)} KB` : 'PG'} hint={data.database.engine} icon={HardDrive} tone="amber" />
        <Stat label="Zamanlayıcı" value={data.scheduler.running ? 'Aktif' : 'Kapalı'} hint={`${data.scheduler.jobs.length} periyodik iş`} icon={Server} tone={data.scheduler.running ? 'lime' : 'red'} />
      </div>

      <Tabs tabs={TABS} value={tab} onChange={setTab} />

      {tab === 'channels' && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <SectionHeader title="Çoklu Kanal" subtitle="Dil, platform, günlük limit ve shadowban riski" icon={Users} />
            <Button size="sm" icon={Plus} onClick={() => { setChannelForm(newChannel()); setChannelModal({}) }}>Kanal ekle</Button>
          </div>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {data.counts.channels === 0 && <EmptyState icon={Users} title="Kanal yok" description="İlk kanalınızı ekleyin." />}
            <ChannelCards
              activeId={channelId}
              onEdit={(channel) => { setChannelForm({ ...channel }); setChannelModal(channel) }}
              onDelete={removeChannel}
            />
          </div>
        </div>
      )}

      {tab === 'keys' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <SectionHeader title="API Köprüleri" subtitle="Anahtarlar maskeli saklanır · boşsa simülasyon modu devrede kalır" icon={KeyRound} />
            <Button size="sm" icon={Save} onClick={() => saveSettings()} loading={mutation.isPending}>Tümünü kaydet</Button>
          </div>
          <div className="grid gap-3 lg:grid-cols-2">
            {KEY_GROUPS.map((group) => {
              const live = group.id === 'llm' ? data.services.llm.mode : data.services[group.id]?.mode
              return (
                <Panel key={group.id} className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <group.icon size={14} className="text-acid" />
                      <p className="text-[12px] font-semibold text-zinc-100">{group.title}</p>
                    </div>
                    <Badge tone={serviceTone(live)} dot>{live === 'live' ? 'canlı' : 'simülasyon'}</Badge>
                  </div>
                  <div className="mt-3 space-y-2.5">
                    {group.keys.map((field) => {
                      const meta = groupedSettings[field.key]
                      const isSecret = field.secret || meta?.is_secret
                      const show = revealed[field.key]
                      return (
                        <Field key={field.key} label={field.label}>
                          <div className="relative">
                            <input
                              type={isSecret && !show ? 'password' : 'text'}
                              value={values[field.key] ?? ''}
                              onChange={(e) => setValues((prev) => ({ ...prev, [field.key]: e.target.value }))}
                              placeholder={field.placeholder}
                              autoComplete="off"
                              className="input mono pr-9 text-[11px]"
                            />
                            {isSecret && (
                              <button
                                type="button"
                                onClick={() => setRevealed((prev) => ({ ...prev, [field.key]: !prev[field.key] }))}
                                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-zinc-500 hover:text-zinc-200"
                                aria-label="Göster / gizle"
                              >
                                {show ? <EyeOff size={13} /> : <Eye size={13} />}
                              </button>
                            )}
                          </div>
                          {meta?.has_value && <span className="mt-1 block text-[9px] text-acid/70">değer kayıtlı — değiştirmek için yeni anahtar girin</span>}
                        </Field>
                      )
                    })}
                  </div>
                  <Button size="xs" variant="outline" className="mt-2.5" icon={Check} onClick={() => saveSettings(group.keys.map((k) => k.key))}>
                    Bu grubu kaydet
                  </Button>
                </Panel>
              )
            })}
          </div>

          <Panel className="p-4">
            <SectionHeader title="Telegram Köprüsü Testi" subtitle="Token yoksa simülasyon logu yazılır" icon={Bot} />
            <div className="mt-3 flex flex-col gap-2 sm:flex-row">
              <input value={telegramText} onChange={(e) => setTelegramText(e.target.value)} className="input flex-1 text-xs" />
              <Button
                size="sm"
                icon={Send}
                onClick={() => mutation.mutate({ path: '/api/settings/telegram/test', body: { text: telegramText }, successMessage: 'Telegram test bildirimi gönderildi' })}
                loading={mutation.isPending}
              >
                Gönder
              </Button>
            </div>
            <p className="mt-2 text-[10px] text-zinc-500">
              Bildirimlerde <span className="mono text-zinc-300">[Onayla] / [Kancayı Değiştir] / [Yedek Havuza At]</span> aksiyonları hazır.
            </p>
          </Panel>
        </div>
      )}

      {tab === 'system' && (
        <div className="grid gap-3 lg:grid-cols-2">
          <Panel className="p-4">
            <SectionHeader title="Operasyon Ayarları" subtitle="Yayın modu, guard seviyesi, limitler" icon={Settings2} />
            <div className="mt-3 space-y-3">
              <Field label="Varsayılan yayın modu">
                <select value={values.auto_publish_default || 'approval_required'} onChange={(e) => setValues((p) => ({ ...p, auto_publish_default: e.target.value }))} className="select text-xs">
                  <option value="approval_required">Onay gerekli</option>
                  <option value="auto">Otomatik yayın</option>
                </select>
              </Field>
              <div className="grid grid-cols-2 gap-2">
                <Field label="Günlük limit">
                  <input type="number" min={1} max={20} value={values.daily_limit_default || 6} onChange={(e) => setValues((p) => ({ ...p, daily_limit_default: e.target.value }))} className="input mono text-xs" />
                </Field>
                <Field label="Guard seviyesi">
                  <select value={values.guard_strictness || 'balanced'} onChange={(e) => setValues((p) => ({ ...p, guard_strictness: e.target.value }))} className="select text-xs">
                    <option value="lenient">Esnek</option>
                    <option value="balanced">Dengeli</option>
                    <option value="strict">Sıkı</option>
                  </select>
                </Field>
              </div>
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <Toggle
                  checked={String(values.simulation_mode).toLowerCase() === 'true'}
                  onChange={(v) => setValues((p) => ({ ...p, simulation_mode: v ? 'true' : 'false' }))}
                  label="Simülasyon modu"
                  description="Anahtarlar eksik olsa bile tüm hat çalışır; gerçek API'ler devre dışı kalır."
                />
              </div>
              <Button size="sm" icon={Save} onClick={() => saveSettings(['auto_publish_default', 'daily_limit_default', 'guard_strictness', 'simulation_mode'])} loading={mutation.isPending}>
                Kaydet
              </Button>
            </div>
          </Panel>

          <Panel className="p-4">
            <SectionHeader title="Servis Durumu" subtitle="Anahtar varlığına göre canlı / simülasyon" icon={ShieldCheck} />
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {Object.entries(data.services).map(([name, meta]) => (
                <div key={name} className="flex items-center justify-between rounded-xl border border-white/[0.07] bg-white/[0.02] px-3 py-2">
                  <span className="text-[11px] capitalize text-zinc-300">{name}</span>
                  <Badge tone={serviceTone(meta.mode)} dot>{meta.mode === 'live' ? 'canlı' : 'simülasyon'}</Badge>
                </div>
              ))}
            </div>
            <div className="mt-3 space-y-1 border-t border-white/[0.06] pt-2">
              <StatLine label="Veritabanı" value={data.database.engine} />
              {data.database.path && <StatLine label="Dosya" value={data.database.path.split('/').slice(-1)[0]} />}
              <StatLine label="Zamanlayıcı" value={data.scheduler.running ? 'çalışıyor' : 'kapalı'} />
              <StatLine label="Kanal sayısı" value={fmtInt(data.counts.channels)} />
              <StatLine label="Lore kaydı" value={fmtInt(data.counts.lore_events)} />
            </div>
          </Panel>

          <Panel className="p-4 lg:col-span-2">
            <SectionHeader title="Zamanlanmış İşler" subtitle="APScheduler · publish kuyruğu & metrik senkronu" icon={Server} />
            <div className="mt-3 grid gap-2 sm:grid-cols-3">
              {data.scheduler.jobs.length === 0 && <p className="text-xs text-zinc-500">Zamanlayıcı kapalı.</p>}
              {data.scheduler.jobs.map((job) => (
                <div key={job.id} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                  <p className="mono text-[10px] text-acid">{job.id}</p>
                  <p className="mt-1 text-[9px] text-zinc-500">sonraki: {job.next_run ? fmtDateTime(job.next_run) : '—'}</p>
                </div>
              ))}
            </div>
            <div className="mt-3 rounded-xl border border-amber/20 bg-amber/[0.05] p-3">
              <p className="flex items-center gap-1.5 text-[10px] font-semibold text-amber"><AlertTriangle size={11} /> Dead-Letter kutusu</p>
              <p className="mt-1 text-[10px] leading-relaxed text-zinc-400">
                3 kez başarısız olan yayınlar (1dk → 5dk → 15dk backoff) izole edilir ve Üretim Hattı'ndan tek tıkla yeniden denenebilir.
              </p>
            </div>
          </Panel>
        </div>
      )}

      {tab === 'security' && (
        <div className="grid gap-3 lg:grid-cols-2">
          <Panel
            className={cn(
              'p-4 lg:col-span-2',
              guard?.kill_switch_active ? 'border-crimson/45 bg-crimson/[0.06]' : '',
            )}
          >
            <SectionHeader
              title="Acil Durdurma (Kill Switch)"
              subtitle="Tek tıkla tüm otomatik TikTok paylaşımını, APScheduler işlerini ve yeni LLM/TTS/Video üretimlerini durdurur"
              icon={ShieldAlert}
              actions={
                <Badge tone={guard?.kill_switch_active ? 'red' : 'lime'} dot>
                  {guard?.kill_switch_active ? 'DURDURULDU' : 'hat açık'}
                </Badge>
              }
            />
            <div className="mt-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <Toggle
                checked={Boolean(guard?.kill_switch_active)}
                onChange={toggleKill}
                disabled={mutation.isPending || !guard}
                label="Acil durdurmayı etkinleştir"
                description="Kuyrukta bekleyen yayınlar silinmez; yalnızca askıya alınır. Devre dışı bırakınca hat kaldığı yerden devam eder."
              />
            </div>
            {guard?.kill_switch_active && (
              <p className="mt-2.5 flex items-start gap-1.5 rounded-xl border border-crimson/30 bg-crimson/[0.1] px-3 py-2 text-[10.5px] leading-relaxed text-[#FCA5A5]">
                <AlertTriangle size={12} className="mt-0.5 shrink-0" />
                Hat donduruldu. Yeni render, senaryo ve toplu üretim istekleri 423 ile reddediliyor.
              </p>
            )}
          </Panel>

          <Panel className="p-4">
            <SectionHeader title="Günlük Harcama Limiti" subtitle="Tahmini üretim maliyeti limiti aşarsa yeni üretim engellenir" icon={Wallet} />
            <div className="mt-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <div className="flex items-end justify-between gap-2">
                <div>
                  <p className="label-xs">Bugünkü tahmini maliyet</p>
                  <p className="mono mt-1 text-xl font-bold text-zinc-100">
                    ${Number(guard?.budget?.spent_usd || 0).toFixed(2)}
                    <span className="ml-1 text-[11px] font-medium text-zinc-500">
                      / {guard?.budget?.unlimited ? 'sınırsız' : `$${Number(guard?.budget?.cap_usd || 0).toFixed(2)}`}
                    </span>
                  </p>
                </div>
                <Badge tone={guard?.budget?.exceeded ? 'red' : 'lime'} dot>
                  {guard?.budget?.exceeded ? 'limit aşıldı' : `${Number(guard?.budget?.percent || 0).toFixed(0)}%`}
                </Badge>
              </div>
              <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-white/[0.07]">
                <div
                  className={cn('h-full rounded-full transition-all', guard?.budget?.exceeded ? 'bg-crimson' : 'bg-acid')}
                  style={{ width: `${Math.min(100, Number(guard?.budget?.percent || 0))}%` }}
                />
              </div>
              <p className="mt-2 text-[9.5px] text-zinc-500">
                {fmtInt(guard?.budget?.videos_today || 0)} video · {fmtInt(guard?.budget?.scripts_today || 0)} senaryo bugün
              </p>
            </div>
            <div className="mt-3 flex items-end gap-2">
              <Field label="Günlük limit (USD)" hint="0 girildiğinde limit devre dışı kalır." className="flex-1">
                <input
                  type="number"
                  min={0}
                  step={0.5}
                  value={budgetInput}
                  onChange={(e) => setBudgetInput(e.target.value)}
                  className="input mono text-xs"
                />
              </Field>
              <Button size="sm" icon={Save} onClick={saveBudget} loading={mutation.isPending}>Kaydet</Button>
            </div>
          </Panel>

          <Panel className="p-4">
            <SectionHeader title="Veritabanı Yedeği" subtitle="WAL dahil tutarlı anlık görüntü — tek dosya .db" icon={Database} />
            <div className="mt-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
              <StatLine label="Motor" value={data.database.engine} />
              <StatLine label="Boyut" value={data.database.size_bytes ? `${(data.database.size_bytes / 1024).toFixed(0)} KB` : '—'} />
              <StatLine label="Dosya" value={data.database.path ? data.database.path.split('/').slice(-1)[0] : 'postgresql'} />
            </div>
            <Button size="sm" variant="secondary" icon={Download} className="mt-3 w-full" onClick={downloadBackup} loading={backingUp}>
              Veritabanı Yedeği İndir
            </Button>
            <p className="mt-2 text-[9.5px] leading-relaxed text-zinc-500">
              Yedek, sunucudaki aktif SQLite dosyasından <span className="mono">VACUUM INTO</span> ile alınır; üretim durmaz.
            </p>
          </Panel>

          <Panel className="p-4 lg:col-span-2">
            <SectionHeader title="Operatör Oturumu" subtitle="JWT · HS256 · tek kullanıcı" icon={ShieldCheck} />
            <div className="mt-3 grid gap-2 sm:grid-cols-3">
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <p className="label-xs">Kullanıcı</p>
                <p className="mono mt-1 text-[12px] font-semibold text-zinc-100">{session?.subject || 'operator'}</p>
              </div>
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <p className="label-xs">Oturum bitişi</p>
                <p className="mono mt-1 text-[12px] font-semibold text-zinc-100">
                  {session?.expires_at ? fmtDateTime(session.expires_at) : '—'}
                </p>
              </div>
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <p className="label-xs">Korunan uçlar</p>
                <p className="mono mt-1 text-[12px] font-semibold text-acid">tüm /api/* + SSE</p>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Button size="sm" variant="danger" icon={LogOut} onClick={signOut}>Çıkış Yap</Button>
              <span className="text-[9.5px] leading-relaxed text-zinc-500">
                Parola <span className="mono text-zinc-400">ADMIN_PASSWORD</span>, imza anahtarı{' '}
                <span className="mono text-zinc-400">JWT_SECRET</span> ortam değişkenlerinden okunur.
              </span>
            </div>
          </Panel>
        </div>
      )}

      {tab === 'audit' && (
        <Panel className="overflow-hidden">
          <div className="p-5 pb-0">
            <SectionHeader title="İşlem Geçmişi" subtitle="Tüm kritik işlemler audit_logs tablosuna yazılır" icon={History} />
          </div>
          <div className="mt-3 divide-y divide-white/[0.04]">
            {data.audit_logs.length === 0 && <p className="p-5 text-xs text-zinc-500">Kayıt yok.</p>}
            {data.audit_logs.map((log) => (
              <div key={log.id} className="flex items-center gap-3 px-5 py-2.5">
                <span className="mono w-24 shrink-0 text-[9px] text-zinc-600">{fmtDateTime(log.created_at)}</span>
                <Badge tone={log.action.includes('delete') ? 'red' : log.action.includes('publish') ? 'lime' : 'zinc'}>{log.action}</Badge>
                <p className="min-w-0 flex-1 truncate text-[10.5px] text-zinc-400">
                  {log.entity_type}{log.entity_id ? ` #${log.entity_id}` : ''} — {log.detail || '—'}
                </p>
                <span className="text-[9px] text-zinc-600">{log.actor}</span>
              </div>
            ))}
          </div>
        </Panel>
      )}

      <Modal
        open={!!channelModal}
        onClose={() => setChannelModal(null)}
        title={channelModal?.id ? 'Kanalı Düzenle' : 'Yeni Kanal'}
        subtitle="Çoklu dil stratejisi için ayrı kanallar oluşturun."
        footer={<><Button variant="ghost" onClick={() => setChannelModal(null)}>İptal</Button><Button icon={Save} onClick={saveChannel} loading={mutation.isPending} disabled={!channelForm.name}>Kaydet</Button></>}
      >
        <div className="space-y-3">
          <Field label="Kanal adı"><input value={channelForm.name} onChange={(e) => setChannelForm({ ...channelForm, name: e.target.value })} className="input text-xs" placeholder="RoachLab TR" /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Handle"><input value={channelForm.handle} onChange={(e) => setChannelForm({ ...channelForm, handle: e.target.value })} className="input mono text-xs" /></Field>
            <Field label="Dil">
              <select value={channelForm.language} onChange={(e) => setChannelForm({ ...channelForm, language: e.target.value })} className="select text-xs">
                {['tr', 'en', 'de', 'es', 'ar'].map((l) => <option key={l} value={l}>{l.toUpperCase()}</option>)}
              </select>
            </Field>
            <Field label="Platform">
              <select value={channelForm.platform} onChange={(e) => setChannelForm({ ...channelForm, platform: e.target.value })} className="select text-xs">
                <option value="tiktok">TikTok</option>
                <option value="instagram_reels">Instagram Reels</option>
                <option value="youtube_shorts">YouTube Shorts</option>
              </select>
            </Field>
            <Field label="Günlük limit"><input type="number" min={1} max={20} value={channelForm.daily_limit} onChange={(e) => setChannelForm({ ...channelForm, daily_limit: e.target.value })} className="input mono text-xs" /></Field>
            <Field label="Durum">
              <select value={channelForm.status} onChange={(e) => setChannelForm({ ...channelForm, status: e.target.value })} className="select text-xs">
                <option value="active">Aktif</option>
                <option value="warming">Isınıyor</option>
                <option value="paused">Duraklatıldı</option>
              </select>
            </Field>
            <Field label="Marka rengi"><input type="color" value={channelForm.brand_color || '#A3E635'} onChange={(e) => setChannelForm({ ...channelForm, brand_color: e.target.value })} className="input h-[38px] p-1" /></Field>
          </div>
        </div>
      </Modal>

      <Modal
        open={resetOpen}
        onClose={() => setResetOpen(false)}
        title="Veritabanı Araçları"
        subtitle="Harici API anahtarı olmadan tüm ekranların dolu görünmesi için Türkçe seed verisi."
        footer={<Button variant="ghost" onClick={() => setResetOpen(false)}>Kapat</Button>}
      >
        <div className="space-y-2">
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
            <p className="text-[11px] font-semibold text-zinc-200">Seed ekle</p>
            <p className="mt-0.5 text-[10px] text-zinc-500">Mevcut veriler korunur; eksik tablolar doldurulur.</p>
            <Button size="sm" variant="outline" className="mt-2" icon={Wand2} onClick={() => seed('seed')} loading={mutation.isPending}>Seed yükle</Button>
          </div>
          <div className="rounded-xl border border-crimson/20 bg-crimson/[0.05] p-3">
            <p className="text-[11px] font-semibold text-[#FCA5A5]">Sıfırla ve yeniden tohumla</p>
            <p className="mt-0.5 text-[10px] text-zinc-500">Tüm tablolar silinir, gerçekçi demo verisi baştan yüklenir.</p>
            <Button size="sm" variant="danger" className="mt-2" icon={Trash2} onClick={() => seed('reset')} loading={mutation.isPending}>Veritabanını sıfırla</Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

function ChannelCards({ activeId, onEdit, onDelete }) {
  const { data: channels = [] } = useApi('/api/channels')
  return (
    <>
      {channels.map((channel) => (
        <Panel key={channel.id} className={cn('p-4', channel.id === activeId && 'border-acid/30')}>
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="h-8 w-1 rounded-full" style={{ background: channel.brand_color }} />
              <div>
                <p className="text-[12.5px] font-semibold text-zinc-100">{channel.name}</p>
                <p className="mono text-[9.5px] text-zinc-500">{channel.handle} · {channel.language.toUpperCase()} · {channel.platform}</p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <Button size="xs" variant="ghost" icon={Pencil} onClick={() => onEdit(channel)} />
              <Button size="xs" variant="ghost" icon={Trash2} onClick={() => onDelete(channel)} />
            </div>
          </div>
          <div className="mt-3 flex items-center justify-between">
            <Badge tone={channel.status === 'active' ? 'lime' : channel.status === 'paused' ? 'amber' : 'sky'} dot>{channel.status}</Badge>
            <span className="mono text-[9.5px] text-zinc-500">{channel.daily_limit}/gün</span>
          </div>
          <div className="mt-2">
            <div className="mb-1 flex justify-between text-[9px] text-zinc-600">
              <span>shadowban riski</span>
              <span className="mono">{Number(channel.shadowban_risk_score).toFixed(0)}/100</span>
            </div>
            <div className="h-1 overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className={cn('h-full rounded-full', channel.shadowban_risk_score >= 60 ? 'bg-crimson' : channel.shadowban_risk_score >= 35 ? 'bg-amber' : 'bg-acid')}
                style={{ width: `${Math.min(100, channel.shadowban_risk_score)}%` }}
              />
            </div>
          </div>
        </Panel>
      ))}
    </>
  )
}
