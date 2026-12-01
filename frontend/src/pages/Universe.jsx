import { useMemo, useState } from 'react'
import {
  BookOpen, Ban, Brain, Check, ChevronRight, Clock3, Dna, Drama, Flame, Layers3,
  Lightbulb, MapPin, Plus, Sparkles, Theater, ToggleLeft, Users, Wand2,
} from 'lucide-react'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, ScoreRing,
  SectionHeader, Stat, Tabs, Toggle, cn,
} from '../components/ui'
import { fmtPct, timeAgo } from '../lib/format'

const TABS = [
  { id: 'patterns', label: 'Mizah Kalıpları', icon: Dna },
  { id: 'characters', label: 'Karakter Kasası', icon: Users },
  { id: 'environments', label: 'Mekan Kasası', icon: MapPin },
  { id: 'series', label: 'Mini Seriler', icon: Theater },
  { id: 'lore', label: 'Evren Hafızası', icon: BookOpen },
]

const ROLE_LABELS = { lead: 'Kıdemli / Lead', foil: 'Çömez / Foil', third: 'Üçüncü karakter' }
const EXPRESSIONS = ['nötr', 'sinirli', 'şaşkın', 'sinsi']

export default function Universe() {
  const { data, isLoading } = useApi('/api/universe')
  const mutation = useApiMutation('PATCH')
  const [tab, setTab] = useState('patterns')
  const [characterModal, setCharacterModal] = useState(false)
  const [environmentModal, setEnvironmentModal] = useState(false)
  const [seriesModal, setSeriesModal] = useState(false)
  const [loreModal, setLoreModal] = useState(false)
  const [expression, setExpression] = useState({})
  const [characterForm, setCharacterForm] = useState({ name: '', archetype_role: 'third', tone_style: '', visual_prompt_lock: '', catchphrase_style: '' })
  const [envForm, setEnvForm] = useState({ name: '', lighting_style: '', ambient_sfx: '', visual_prompt_lock: '' })
  const [seriesForm, setSeriesForm] = useState({ title: '', premise: '', target_episodes: 12, channel_id: '', characters_json: [] })
  const [loreForm, setLoreForm] = useState({ series_id: '', episode_ref: '', event_summary: '' })

  const stats = data?.stats || {}
  const seriesOptions = data?.series || []

  const savePattern = (pattern, patch) => {
    mutation.mutate({ path: `/api/universe/patterns/${pattern.id}`, body: patch, successMessage: 'Kalıp güncellendi' })
  }

  const addCharacter = () => {
    mutation.mutate(
      { path: '/api/universe/characters', body: characterForm, successMessage: 'Karakter eklendi' },
      { onSuccess: () => { setCharacterModal(false); setCharacterForm({ name: '', archetype_role: 'third', tone_style: '', visual_prompt_lock: '', catchphrase_style: '' }) } },
    )
  }
  const addEnvironment = () => {
    mutation.mutate(
      { path: '/api/universe/environments', body: envForm, successMessage: 'Mekan eklendi' },
      { onSuccess: () => { setEnvironmentModal(false); setEnvForm({ name: '', lighting_style: '', ambient_sfx: '', visual_prompt_lock: '' }) } },
    )
  }
  const addSeries = () => {
    mutation.mutate(
      { path: '/api/universe/series', body: { ...seriesForm, channel_id: seriesForm.channel_id ? Number(seriesForm.channel_id) : null, characters_json: [] }, successMessage: 'Seri oluşturuldu' },
      { onSuccess: () => { setSeriesModal(false); setSeriesForm({ title: '', premise: '', target_episodes: 12, channel_id: '', characters_json: [] }) } },
    )
  }
  const addLore = () => {
    mutation.mutate(
      { path: '/api/universe/lore', body: { ...loreForm, series_id: loreForm.series_id ? Number(loreForm.series_id) : null, involved_characters_json: [] }, successMessage: 'Evren hafızasına eklendi' },
      { onSuccess: () => { setLoreModal(false); setLoreForm({ series_id: '', episode_ref: '', event_summary: '' }) } },
    )
  }

  if (isLoading || !data) return <PageSkeleton />

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">EVREn BELLEĞİ</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">Kalıp, karakter ve mekan kasası</h1>
          <p className="mt-1 text-xs text-zinc-500">7 mizah mekaniği, referans kilitleri ve geçmiş bölüm göndermeleri.</p>
        </div>
        <div className="flex gap-2">
          {tab === 'characters' && <Button size="sm" icon={Plus} onClick={() => setCharacterModal(true)}>Karakter ekle</Button>}
          {tab === 'environments' && <Button size="sm" icon={Plus} onClick={() => setEnvironmentModal(true)}>Mekan ekle</Button>}
          {tab === 'series' && <Button size="sm" icon={Plus} onClick={() => setSeriesModal(true)}>Seri oluştur</Button>}
          {tab === 'lore' && <Button size="sm" icon={Plus} onClick={() => setLoreModal(true)}>Gönderme ekle</Button>}
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Aktif Kalıp" value={stats.patterns} hint={`${stats.blacklisted} kara listede`} icon={Dna} />
        <Stat label="Karakter" value={stats.characters} hint="Referans + ses profili kilitli" icon={Users} tone="sky" />
        <Stat label="Mekan" value={stats.environments} hint="Işık ve ambiyans kilitli" icon={MapPin} tone="amber" />
        <Stat label="Evren Hafızası" value={stats.lore_events} hint={`${stats.series} mini seri bağlı`} icon={BookOpen} />
      </div>

      <Tabs tabs={TABS.map((t) => ({ ...t, value: t.id, count: data[t.id === 'patterns' ? 'patterns' : t.id]?.length }))} value={tab} onChange={setTab} />

      {tab === 'patterns' && (
        <div className="grid gap-3 lg:grid-cols-2">
          {data.patterns.map((pattern) => (
            <Panel key={pattern.id} className={cn('p-4', pattern.is_blacklisted && 'border-crimson/20 bg-crimson/[0.03]')}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <p className="font-display text-sm font-bold text-zinc-100">{pattern.name}</p>
                    {pattern.is_blacklisted && <Badge tone="red" dot>kara liste</Badge>}
                    <Badge tone={pattern.category === 'comedy_mechanic' ? 'lime' : pattern.category === 'loop_pattern' ? 'sky' : 'violet'}>
                      {pattern.category === 'comedy_mechanic' ? 'mekanik' : pattern.category === 'loop_pattern' ? 'loop' : 'yorum tuzağı'}
                    </Badge>
                  </div>
                  <p className="mono mt-0.5 text-[9px] text-zinc-600">{pattern.slug}</p>
                </div>
                <ScoreRing score={pattern.weight_score} size={52} label="ağırlık" />
              </div>
              <p className="mt-2 line-clamp-2 text-[10.5px] leading-relaxed text-zinc-500">{pattern.description}</p>
              <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2">
                  <p className="mono text-xs font-bold text-zinc-200">{pattern.usage_count}</p>
                  <p className="text-[8px] uppercase tracking-wider text-zinc-600">kullanım</p>
                </div>
                <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2">
                  <p className="mono text-xs font-bold text-acid">{fmtPct(pattern.avg_retention_rate)}</p>
                  <p className="text-[8px] uppercase tracking-wider text-zinc-600">tutunma</p>
                </div>
                <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2">
                  <p className="mono text-xs font-bold text-sky-300">{fmtPct(pattern.avg_engagement_rate)}</p>
                  <p className="text-[8px] uppercase tracking-wider text-zinc-600">etkileşim</p>
                </div>
              </div>
              <div className="mt-3">
                <div className="mb-1 flex items-center justify-between text-[9px] text-zinc-600">
                  <span className="flex items-center gap-1"><Clock3 size={10} /> soğuma {pattern.cooldown_hours} sa</span>
                  <span>{pattern.last_used_at ? `son: ${timeAgo(pattern.last_used_at)}` : 'hiç kullanılmadı'}</span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="range" min="1" max="10" step="0.1" defaultValue={pattern.weight_score}
                    onMouseUp={(e) => savePattern(pattern, { weight_score: Number(e.target.value) })}
                    className="flex-1"
                  />
                  <Button
                    size="xs"
                    variant={pattern.is_blacklisted ? 'secondary' : 'ghost'}
                    icon={Ban}
                    onClick={() => savePattern(pattern, { is_blacklisted: !pattern.is_blacklisted, blacklist_reason: pattern.is_blacklisted ? null : 'Operatör tarafından kara listeye alındı.' })}
                  >
                    {pattern.is_blacklisted ? 'Çıkar' : 'Kara liste'}
                  </Button>
                </div>
                {pattern.blacklist_reason && <p className="mt-1.5 text-[9px] text-crimson/80">{pattern.blacklist_reason}</p>}
              </div>
            </Panel>
          ))}
        </div>
      )}

      {tab === 'characters' && (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {data.characters.map((character) => {
            const currentExpr = expression[character.id] || 'nötr'
            const refs = character.reference_images_json || []
            const ref = refs.find((r) => r.expression === currentExpr) || refs[0]
            return (
              <Panel key={character.id} className="overflow-hidden">
                <div className="relative aspect-[4/3] overflow-hidden border-b border-white/[0.06] bg-[#0C0C0F]">
                  {ref?.image_url ? (
                    <img src={ref.image_url} alt={`${character.name} — ${currentExpr}`} className="h-full w-full object-cover" loading="lazy" />
                  ) : (
                    <div className="flex h-full items-center justify-center text-3xl">🪳</div>
                  )}
                  <div className="absolute left-2.5 top-2.5 flex gap-1">
                    {EXPRESSIONS.map((expr) => (
                      <button
                        key={expr}
                        onClick={() => setExpression((prev) => ({ ...prev, [character.id]: expr }))}
                        className={cn('rounded-md border px-1.5 py-0.5 text-[8.5px] font-semibold backdrop-blur', currentExpr === expr ? 'border-acid/50 bg-acid/20 text-acid' : 'border-white/10 bg-black/40 text-white/60')}
                      >
                        {expr}
                      </button>
                    ))}
                  </div>
                  <div className="absolute bottom-2 right-2.5">
                    <Badge tone={character.is_active ? 'lime' : 'zinc'} dot>{character.is_active ? 'aktif' : 'pasif'}</Badge>
                  </div>
                </div>
                <div className="p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-display text-sm font-bold text-zinc-100">{character.name}</p>
                      <p className="text-[9.5px] text-zinc-500">{ROLE_LABELS[character.archetype_role] || character.archetype_role}</p>
                    </div>
                    <div className="text-right">
                      <p className="mono text-[10px] text-zinc-400">{character.usage_count} kullanım</p>
                      <p className="mono text-[8.5px] text-zinc-600">{character.voice_profile_id}</p>
                    </div>
                  </div>
                  <p className="mt-2 line-clamp-2 text-[10.5px] leading-relaxed text-zinc-500">{character.tone_style}</p>
                  <div className="mt-2 rounded-lg border border-white/[0.06] bg-white/[0.02] p-2">
                    <p className="text-[8px] uppercase tracking-wider text-zinc-600">yakalama cümlesi</p>
                    <p className="mt-0.5 text-[10px] italic leading-snug text-zinc-300">{character.catchphrase_style}</p>
                  </div>
                  <div className="mt-3 flex items-center justify-between">
                    <span className="text-[9px] text-zinc-600">ses hızı {character.speaking_pace}x</span>
                    <Toggle
                      checked={character.is_active}
                      onChange={(v) => mutation.mutate({ path: `/api/universe/characters/${character.id}`, body: { is_active: v }, successMessage: 'Karakter güncellendi' })}
                    />
                  </div>
                </div>
              </Panel>
            )
          })}
        </div>
      )}

      {tab === 'environments' && (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {data.environments.map((env) => (
            <Panel key={env.id} className="p-4">
              <div className="flex items-start justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-amber/20 bg-amber/10 text-amber">
                  <MapPin size={17} />
                </div>
                <Toggle
                  checked={env.is_active}
                  onChange={(v) => mutation.mutate({ path: `/api/universe/environments/${env.id}`, body: { is_active: v }, successMessage: 'Mekan güncellendi' })}
                />
              </div>
              <p className="mt-3 font-display text-sm font-bold text-zinc-100">{env.name}</p>
              <div className="mt-2 space-y-1.5 text-[10px] text-zinc-500">
                <p><span className="text-zinc-600">Işık:</span> {env.lighting_style}</p>
                <p><span className="text-zinc-600">Ambiyans:</span> {env.ambient_sfx}</p>
              </div>
              <p className="mt-2 line-clamp-2 rounded-lg border border-white/[0.06] bg-white/[0.02] p-2 text-[9.5px] leading-relaxed text-zinc-500">
                {env.visual_prompt_lock}
              </p>
              <div className="mt-3 flex items-center justify-between text-[9px] text-zinc-600">
                <span>{env.usage_count} kullanım</span>
                <span className="text-acid/70">prompt lock</span>
              </div>
            </Panel>
          ))}
        </div>
      )}

      {tab === 'series' && (
        <div className="grid gap-3 lg:grid-cols-2">
          {data.series.map((series) => (
            <Panel key={series.id} className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-display text-sm font-bold text-zinc-100">{series.title}</p>
                  <p className="text-[9.5px] text-zinc-500">{series.channel_name} · {series.script_count} senaryo · {series.lore_count} lore</p>
                </div>
                <Badge tone={series.status === 'active' ? 'lime' : 'zinc'} dot>{series.status}</Badge>
              </div>
              <p className="mt-2 text-[10.5px] leading-relaxed text-zinc-500">{series.premise}</p>
              <div className="mt-3">
                <div className="mb-1 flex justify-between text-[10px]">
                  <span className="text-zinc-500">Bölüm {series.current_episode} / {series.target_episodes}</span>
                  <span className="mono text-acid">{Math.round((series.current_episode / Math.max(1, series.target_episodes)) * 100)}%</span>
                </div>
                <Progress value={(series.current_episode / Math.max(1, series.target_episodes)) * 100} />
              </div>
              <div className="mt-3 flex flex-wrap gap-1">
                {(series.characters || []).map((name) => <span key={name} className="chip">{name}</span>)}
                {(!series.characters || series.characters.length === 0) && <span className="text-[9px] text-zinc-600">Karakter atanmadı</span>}
              </div>
            </Panel>
          ))}
        </div>
      )}

      {tab === 'lore' && (
        <Panel className="p-4">
          <SectionHeader title="Evren Hafızası" subtitle="Yeni senaryolara otomatik callback olarak enjekte edilir" icon={Brain} />
          <div className="relative mt-5 space-y-4 before:absolute before:bottom-2 before:left-[7px] before:top-2 before:w-px before:bg-white/10">
            {data.lore.map((event) => (
              <div key={event.id} className="relative pl-6">
                <span className="absolute left-0 top-1.5 h-3.5 w-3.5 rounded-full border-2 border-[#111114] bg-acid" />
                <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge tone="sky">{event.series_title}</Badge>
                      <span className="mono text-[9px] text-zinc-500">{event.episode_ref}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="mono text-[9px] text-zinc-600">{event.callback_count} callback</span>
                      <span className="text-[9px] text-zinc-700">{timeAgo(event.created_at)}</span>
                    </div>
                  </div>
                  <p className="mt-1.5 text-[11px] leading-relaxed text-zinc-300">{event.event_summary}</p>
                  {event.character_names?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1">
                      {event.character_names.map((name) => <span key={name} className="chip">{name}</span>)}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {data.lore.length === 0 && <EmptyState icon={BookOpen} title="Hafıza boş" description="İlk göndermeyi ekleyerek seriye süreklilik kazandır." />}
          </div>
        </Panel>
      )}

      {/* Modallar */}
      <Modal open={characterModal} onClose={() => setCharacterModal(false)} title="Yeni karakter" subtitle="Referans promptu ve ses profili kilidiyle birlikte ekle." footer={<><Button variant="ghost" onClick={() => setCharacterModal(false)}>Vazgeç</Button><Button onClick={addCharacter} loading={mutation.isPending}>Ekle</Button></>}>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="İsim"><input className="input" value={characterForm.name} onChange={(e) => setCharacterForm({ ...characterForm, name: e.target.value })} /></Field>
          <Field label="Rol">
            <select className="select" value={characterForm.archetype_role} onChange={(e) => setCharacterForm({ ...characterForm, archetype_role: e.target.value })}>
              {Object.entries(ROLE_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </Field>
          <Field label="Ton / oyunculuk" className="sm:col-span-2"><input className="input" value={characterForm.tone_style} onChange={(e) => setCharacterForm({ ...characterForm, tone_style: e.target.value })} /></Field>
          <Field label="Yakalama cümlesi" className="sm:col-span-2"><input className="input" value={characterForm.catchphrase_style} onChange={(e) => setCharacterForm({ ...characterForm, catchphrase_style: e.target.value })} /></Field>
          <Field label="Görsel prompt kilidi" className="sm:col-span-2"><textarea className="input min-h-[80px]" value={characterForm.visual_prompt_lock} onChange={(e) => setCharacterForm({ ...characterForm, visual_prompt_lock: e.target.value })} /></Field>
        </div>
      </Modal>

      <Modal open={environmentModal} onClose={() => setEnvironmentModal(false)} title="Yeni mekan" subtitle="Işık ve ambiyans stilini kilitle." footer={<><Button variant="ghost" onClick={() => setEnvironmentModal(false)}>Vazgeç</Button><Button onClick={addEnvironment} loading={mutation.isPending}>Ekle</Button></>}>
        <div className="grid gap-3">
          <Field label="İsim"><input className="input" value={envForm.name} onChange={(e) => setEnvForm({ ...envForm, name: e.target.value })} /></Field>
          <Field label="Işık stili"><input className="input" value={envForm.lighting_style} onChange={(e) => setEnvForm({ ...envForm, lighting_style: e.target.value })} /></Field>
          <Field label="Ambiyans SFX"><input className="input" value={envForm.ambient_sfx} onChange={(e) => setEnvForm({ ...envForm, ambient_sfx: e.target.value })} /></Field>
          <Field label="Görsel prompt kilidi"><textarea className="input min-h-[80px]" value={envForm.visual_prompt_lock} onChange={(e) => setEnvForm({ ...envForm, visual_prompt_lock: e.target.value })} /></Field>
        </div>
      </Modal>

      <Modal open={seriesModal} onClose={() => setSeriesModal(false)} title="Yeni mini seri" subtitle="Seri hafızası ve bölüm sayacı otomatik yönetilir." footer={<><Button variant="ghost" onClick={() => setSeriesModal(false)}>Vazgeç</Button><Button onClick={addSeries} loading={mutation.isPending}>Oluştur</Button></>}>
        <div className="grid gap-3">
          <Field label="Başlık"><input className="input" value={seriesForm.title} onChange={(e) => setSeriesForm({ ...seriesForm, title: e.target.value })} /></Field>
          <Field label="Öncül"><textarea className="input min-h-[80px]" value={seriesForm.premise} onChange={(e) => setSeriesForm({ ...seriesForm, premise: e.target.value })} /></Field>
          <Field label="Hedef bölüm"><input type="number" className="input mono" value={seriesForm.target_episodes} onChange={(e) => setSeriesForm({ ...seriesForm, target_episodes: Number(e.target.value) })} /></Field>
          <Field label="Kanal">
            <select className="select" value={seriesForm.channel_id} onChange={(e) => setSeriesForm({ ...seriesForm, channel_id: e.target.value })}>
              <option value="">Kanal seçilmedi</option>
              {data.series.map((s) => <option key={s.id} value={s.channel_id}>{s.channel_name}</option>).filter((v, i, arr) => arr.findIndex((x) => x.props.value === v.props.value) === i)}
            </select>
          </Field>
        </div>
      </Modal>

      <Modal open={loreModal} onClose={() => setLoreModal(false)} title="Evren hafızasına gönderme" subtitle="Yeni senaryolarda otomatik callback olarak kullanılır." footer={<><Button variant="ghost" onClick={() => setLoreModal(false)}>Vazgeç</Button><Button onClick={addLore} loading={mutation.isPending}>Ekle</Button></>}>
        <div className="grid gap-3">
          <Field label="Seri">
            <select className="select" value={loreForm.series_id} onChange={(e) => setLoreForm({ ...loreForm, series_id: e.target.value })}>
              <option value="">Genel evren</option>
              {seriesOptions.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select>
          </Field>
          <Field label="Bölüm referansı"><input className="input" placeholder="Bölüm 3" value={loreForm.episode_ref} onChange={(e) => setLoreForm({ ...loreForm, episode_ref: e.target.value })} /></Field>
          <Field label="Olay özeti"><textarea className="input min-h-[90px]" value={loreForm.event_summary} onChange={(e) => setLoreForm({ ...loreForm, event_summary: e.target.value })} /></Field>
        </div>
      </Modal>
    </div>
  )
}
