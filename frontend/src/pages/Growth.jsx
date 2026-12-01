import { useState } from 'react'
import {
  BookOpen, Calendar, Clapperboard, Copy, DollarSign, Film, Gift, Globe, Heart, Megaphone,
  MessageCircle, Newspaper, Radio, Scissors, Sparkles, Trophy, Tv, Users, Wand2,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, SectionHeader, Tabs, cn,
} from '../components/ui'
import { fmtMoney } from '../lib/format'

const TABS = [
  { value: 'story', label: 'Story Arc', icon: BookOpen },
  { value: 'news', label: 'News-to-Roach', icon: Newspaper },
  { value: 'seasonal', label: 'Seasonal', icon: Calendar },
  { value: 'autopsy', label: 'Autopsy', icon: Scissors },
  { value: 'comment', label: 'Comment Bot', icon: MessageCircle },
  { value: 'cameo', label: 'Fan Cameo', icon: Users },
  { value: 'cover', label: 'Cover/Frame', icon: Film },
  { value: 'crosspost', label: 'Cross-Post', icon: Globe },
  { value: 'autoswap', label: 'Auto-Swap', icon: Copy },
  { value: 'dub', label: 'Auto-Dub', icon: Radio },
  { value: 'blooper', label: 'Blooper Vault', icon: Clapperboard },
  { value: 'merch', label: 'Merch', icon: Gift },
  { value: 'lofi', label: 'Lo-Fi Stream', icon: Tv },
  { value: 'digest', label: 'Weekly Digest', icon: Megaphone },
]

export default function Growth() {
  const { channelId, channel } = useChannel()
  const mutation = useApiMutation()
  const [tab, setTab] = useState('story')
  if (!channel) return <PageSkeleton />
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">BÜYÜME & TOPLULUK & GELİR</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Büyüme <span className="text-zinc-600">/</span> <span className="text-acid">modüller</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · Faz 3 büyüme & topluluk & gelir modülleri</p>
        </div>
      </div>
      <Tabs tabs={TABS} value={tab} onChange={setTab} />
      {tab === 'story' && <StoryTab mutation={mutation} />}
      {tab === 'news' && <NewsTab mutation={mutation} channelId={channelId} />}
      {tab === 'seasonal' && <SeasonalTab mutation={mutation} />}
      {tab === 'autopsy' && <AutopsyTab mutation={mutation} />}
      {tab === 'comment' && <CommentTab mutation={mutation} />}
      {tab === 'cameo' && <CameoTab mutation={mutation} />}
      {tab === 'cover' && <CoverTab mutation={mutation} />}
      {tab === 'crosspost' && <CrossPostTab mutation={mutation} />}
      {tab === 'autoswap' && <AutoSwapTab mutation={mutation} />}
      {tab === 'dub' && <DubTab mutation={mutation} />}
      {tab === 'blooper' && <BlooperTab mutation={mutation} />}
      {tab === 'merch' && <MerchTab mutation={mutation} />}
      {tab === 'lofi' && <LofiTab mutation={mutation} />}
      {tab === 'digest' && <DigestTab mutation={mutation} />}
    </div>
  )
}

/* ---------- Story Arc ---------- */
function StoryTab({ mutation }) {
  const { data: rels = [] } = useApi('/api/relationships')
  const [form, setForm] = useState({ character_a_id: '', character_b_id: '', trust_score: 5, hostility_score: 0, last_event: '' })
  const [result, setResult] = useState(null)
  const create = () => {
    mutation.mutate(
      { path: '/api/relationships', body: { ...form, character_a_id: Number(form.character_a_id), character_b_id: Number(form.character_b_id) }, successMessage: 'İlişki eklendi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Story Arc Engine" subtitle="Karakter ilişki puanları ve sezon yay" icon={BookOpen} />
      <Panel className="p-4 space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Karakter A ID"><input className="input text-xs" value={form.character_a_id} onChange={(e) => setForm({ ...form, character_a_id: e.target.value })} /></Field>
          <Field label="Karakter B ID"><input className="input text-xs" value={form.character_b_id} onChange={(e) => setForm({ ...form, character_b_id: e.target.value })} /></Field>
          <Field label="Güven"><input type="number" className="input text-xs" value={form.trust_score} onChange={(e) => setForm({ ...form, trust_score: Number(e.target.value) })} /></Field>
          <Field label="Düşmanlık"><input type="number" className="input text-xs" value={form.hostility_score} onChange={(e) => setForm({ ...form, hostility_score: Number(e.target.value) })} /></Field>
          <Field label="Son olay" className="sm:col-span-2"><input className="input text-xs" value={form.last_event} onChange={(e) => setForm({ ...form, last_event: e.target.value })} /></Field>
        </div>
        <Button icon={BookOpen} onClick={create} loading={mutation.isPending}>İlişki ekle</Button>
      </Panel>
      {rels.length > 0 && (
        <Panel className="p-4">
          <p className="label-xs mb-2">Mevcut İlişkiler</p>
          <div className="space-y-1.5">
            {rels.map((r) => (
              <div key={r.id} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 text-[10px]">
                <span className="font-semibold text-zinc-200">{r.character_a_id} ↔ {r.character_b_id}</span>
                <span className="ml-2 text-zinc-500">güven {r.trust_score} · düşmanlık {r.hostility_score}</span>
                {r.last_event && <p className="mt-1 text-zinc-400">{r.last_event}</p>}
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------- News-to-Roach ---------- */
function NewsTab({ mutation, channelId }) {
  const { data: news = [] } = useApi('/api/v3/news')
  const [headline, setHeadline] = useState('')
  const [source, setSource] = useState('')
  const [url, setUrl] = useState('')
  const addNews = () => {
    mutation.mutate({ path: '/api/v3/news', body: { headline, source, url }, successMessage: 'Haber eklendi' })
  }
  const hijack = (id) => {
    mutation.mutate({ path: `/api/v3/news/${id}/hijack`, body: { channel_id: channelId }, successMessage: 'Senaryo üretildi' })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="News-to-Roach Hijack" subtitle="Haberleri mini-dünya komedisine çevir" icon={Newspaper} />
      <Panel className="p-4 space-y-3">
        <Field label="Başlık"><input className="input text-xs" value={headline} onChange={(e) => setHeadline(e.target.value)} /></Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Kaynak"><input className="input text-xs" value={source} onChange={(e) => setSource(e.target.value)} /></Field>
          <Field label="URL"><input className="input text-xs" value={url} onChange={(e) => setUrl(e.target.value)} /></Field>
        </div>
        <Button icon={Newspaper} onClick={addNews} loading={mutation.isPending} disabled={!headline}>Haber ekle</Button>
      </Panel>
      <Panel className="p-4">
        <p className="label-xs mb-2">Haberler</p>
        {news.length === 0 ? <p className="text-xs text-zinc-500">Haber yok.</p> : (
          <div className="space-y-1.5">
            {news.map((n) => (
              <div key={n.id} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                <p className="text-[11px] font-semibold text-zinc-200">{n.headline}</p>
                <p className="mt-0.5 text-[9px] text-zinc-500">{n.source} {n.url && `· ${n.url}`}</p>
                {n.adapted_idea && <p className="mt-1 text-[10px] text-acid">{n.adapted_idea}</p>}
                <div className="mt-2 flex gap-1.5">
                  <Button size="xs" icon={Sparkles} onClick={() => hijack(n.id)} loading={mutation.isPending}>Hijack → Senaryo</Button>
                </div>
                {n.script_id && <p className="mt-1 text-[9px] text-zinc-500">Senaryo #{n.script_id}</p>}
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}

/* ---------- Seasonal ---------- */
function SeasonalTab({ mutation }) {
  const { data: items = [] } = useApi('/api/v3/seasonal')
  const [form, setForm] = useState({ name: '', event_date: '', concept: '' })
  const add = () => {
    mutation.mutate({ path: '/api/v3/seasonal', body: form, successMessage: 'Etkinlik eklendi' })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Seasonal Auto-Planner" subtitle="Takvim bazlı otomatik yayın planı" icon={Calendar} />
      <Panel className="p-4 space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Etkinlik adı"><input className="input text-xs" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <Field label="Tarih"><input className="input text-xs" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} placeholder="2025-02-14" /></Field>
          <Field label="Konsept" className="sm:col-span-2"><input className="input text-xs" value={form.concept} onChange={(e) => setForm({ ...form, concept: e.target.value })} /></Field>
        </div>
        <Button icon={Calendar} onClick={add} loading={mutation.isPending} disabled={!form.name}>Ekle</Button>
      </Panel>
      <Panel className="p-4">
        <p className="label-xs mb-2">Etkinlikler</p>
        {items.length === 0 ? <p className="text-xs text-zinc-500">Etkinlik yok.</p> : (
          <div className="space-y-1.5">
            {items.map((it) => (
              <div key={it.id} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 text-[10px]">
                <span className="font-semibold text-zinc-200">{it.name}</span>
                <span className="ml-2 text-zinc-500">{it.event_date}</span>
                {it.concept && <p className="mt-1 text-zinc-400">{it.concept}</p>}
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}

/* ---------- Autopsy ---------- */
function AutopsyTab({ mutation }) {
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/autopsy', body: {}, successMessage: 'Autopsy tamamlandı' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Multimodal Video Autopsy" subtitle="Kare kare sorun tespiti ve skor" icon={Scissors} />
      <Panel className="p-4 space-y-3">
        <Button icon={Scissors} onClick={run} loading={mutation.isPending}>Autopsy çalıştır</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Skor" value={`${result.score}/10`} />
          <div className="space-y-1.5">
            {(result.warnings || []).map((w, i) => (
              <div key={i} className="rounded-lg border border-amber/20 bg-amber/[0.06] p-2 text-[10px] text-amber">
                Kare {w.frame}: {w.issue}
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------- Comment Bot ---------- */
function CommentTab({ mutation }) {
  const [persona, setPersona] = useState('biyikli')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/comment-reply', body: { persona }, successMessage: 'Yanıt üretildi' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="In-Character Comment Bot" subtitle="Karakter persona'sıyla yorum yanıtı" icon={MessageCircle} />
      <Panel className="p-4 space-y-3">
        <Field label="Persona">
          <select className="select text-xs" value={persona} onChange={(e) => setPersona(e.target.value)}>
            <option value="biyikli">Bıyıklı</option>
            <option value="genc">Genç</option>
          </select>
        </Field>
        <Button icon={MessageCircle} onClick={run} loading={mutation.isPending}>Yanıt üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4">
          <p className="label-xs mb-1">Persona: {result.persona}</p>
          <p className="text-sm text-zinc-200">{result.reply}</p>
        </Panel>
      )}
    </div>
  )
}

/* ---------- Fan Cameo ---------- */
function CameoTab({ mutation }) {
  const [fanName, setFanName] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/fan-cameo', body: { fan_name: fanName }, successMessage: 'Cameo oluşturuldu' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Fan Cameo" subtitle="Takipçiyi mini dünyaya konuk et" icon={Users} />
      <Panel className="p-4 space-y-3">
        <Field label="Fan adı"><input className="input text-xs" value={fanName} onChange={(e) => setFanName(e.target.value)} placeholder="Takipçi" /></Field>
        <Button icon={Users} onClick={run} loading={mutation.isPending}>Cameo üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Fan" value={result.fan} />
          <StatLine label="Rol" value={result.role} />
          <StatLine label="Senaryo tohumu" value={result.script_seed} />
        </Panel>
      )}
    </div>
  )
}

/* ---------- Cover ---------- */
function CoverTab({ mutation }) {
  const [scriptId, setScriptId] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/cover', body: { script_id: scriptId ? Number(scriptId) : null }, successMessage: 'Kapak üretildi' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Hook Frame / Cover + 3'lü Profil Izgarası" subtitle="En vurucu kare + 2-3 kelime" icon={Film} />
      <Panel className="p-4 space-y-3">
        <Field label="Senaryo ID (opsiyonel)"><input className="input text-xs" value={scriptId} onChange={(e) => setScriptId(e.target.value)} /></Field>
        <Button icon={Film} onClick={run} loading={mutation.isPending}>Kapak üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Kapak metni" value={result.cover_text} />
          <StatLine label="Kare ipucu" value={result.frame_hint} />
          <StatLine label="Grid önizleme" value={result.grid_preview} />
        </Panel>
      )}
    </div>
  )
}

/* ---------- Cross-Post ---------- */
function CrossPostTab({ mutation }) {
  const [videoId, setVideoId] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/cross-post', body: { video_id: videoId ? Number(videoId) : null }, successMessage: 'Cross-post planlandı' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Cross-Post Adaptörü" subtitle="TikTok / Reels / Shorts zamanlama" icon={Globe} />
      <Panel className="p-4 space-y-3">
        <Field label="Video ID (opsiyonel)"><input className="input text-xs" value={videoId} onChange={(e) => setVideoId(e.target.value)} /></Field>
        <Button icon={Globe} onClick={run} loading={mutation.isPending}>Planla</Button>
      </Panel>
      {result && (
        <Panel className="p-4">
          <p className="label-xs mb-2">Zamanlama</p>
          <div className="space-y-1.5">
            {(result.schedule || []).map((s, i) => (
              <div key={i} className="flex items-center justify-between rounded-lg border border-white/[0.06] bg-white/[0.02] px-2 py-1.5 text-[10px]">
                <span className="text-zinc-300">{s.platform}</span>
                <span className="mono text-zinc-500">{s.at}</span>
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------- Auto-Swap ---------- */
function AutoSwapTab({ mutation }) {
  const [videoId, setVideoId] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/auto-swap', body: { video_id: videoId ? Number(videoId) : null }, successMessage: 'B-varyantına geçildi' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Auto-Swap B-Variant" subtitle="Başlık ve kapak B varyantına al" icon={Copy} />
      <Panel className="p-4 space-y-3">
        <Field label="Video ID"><input className="input text-xs" value={videoId} onChange={(e) => setVideoId(e.target.value)} /></Field>
        <Button icon={Copy} onClick={run} loading={mutation.isPending} disabled={!videoId}>Swap</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Video" value={result.video_id} />
          <StatLine label="Aksiyon" value={result.action} />
          <StatLine label="Durum" value={result.status} />
        </Panel>
      )}
    </div>
  )
}

/* ---------- Auto-Dub ---------- */
function DubTab({ mutation }) {
  const [videoId, setVideoId] = useState('')
  const [langs, setLangs] = useState('en,es,ar')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/dub', body: { video_id: videoId ? Number(videoId) : null, languages: langs.split(',').map((l) => l.trim()).filter(Boolean) }, successMessage: 'Dub kuyruğa alındı' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Auto-Dubbing" subtitle="Çok dilli ses+altyazı uyarlaması" icon={Radio} />
      <Panel className="p-4 space-y-3">
        <Field label="Video ID"><input className="input text-xs" value={videoId} onChange={(e) => setVideoId(e.target.value)} /></Field>
        <Field label="Diller (virgülle)"><input className="input text-xs" value={langs} onChange={(e) => setLangs(e.target.value)} /></Field>
        <Button icon={Radio} onClick={run} loading={mutation.isPending}>Dub</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Video" value={result.video_id} />
          <StatLine label="Diller" value={(result.languages || []).join(', ')} />
          <StatLine label="Durum" value={result.status} />
          <p className="text-[10px] text-zinc-500">{result.note}</p>
        </Panel>
      )}
    </div>
  )
}

/* ---------- Blooper ---------- */
function BlooperTab({ mutation }) {
  const { data: bloopers = [] } = useApi('/api/v3/bloopers')
  const [form, setForm] = useState({ title: '', reason: '', file_url: '', video_id: '' })
  const add = () => {
    mutation.mutate({ path: '/api/v3/bloopers', body: { ...form, video_id: form.video_id ? Number(form.video_id) : null }, successMessage: 'Blooper eklendi' })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Blooper Vault" subtitle="Çekim hataları ve komik anlar" icon={Clapperboard} />
      <Panel className="p-4 space-y-3">
        <Field label="Başlık"><input className="input text-xs" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
        <Field label="Neden"><input className="input text-xs" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} /></Field>
        <Field label="Dosya URL"><input className="input text-xs" value={form.file_url} onChange={(e) => setForm({ ...form, file_url: e.target.value })} /></Field>
        <Field label="Video ID (ops)"><input className="input text-xs" value={form.video_id} onChange={(e) => setForm({ ...form, video_id: e.target.value })} /></Field>
        <Button icon={Clapperboard} onClick={add} loading={mutation.isPending} disabled={!form.title}>Ekle</Button>
      </Panel>
      <Panel className="p-4">
        <p className="label-xs mb-2">Bloopers</p>
        {bloopers.length === 0 ? <p className="text-xs text-zinc-500">Blooper yok.</p> : (
          <div className="space-y-1.5">
            {bloopers.map((b) => (
              <div key={b.id} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 text-[10px]">
                <span className="font-semibold text-zinc-200">{b.title}</span>
                {b.reason && <span className="ml-2 text-zinc-500">· {b.reason}</span>}
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}

/* ---------- Merch ---------- */
function MerchTab({ mutation }) {
  const [form, setForm] = useState({ title: 'Viral replik', kind: 'sticker', script_id: '', video_id: '', image_url: '' })
  const [result, setResult] = useState(null)
  const create = () => {
    mutation.mutate(
      { path: '/api/v3/merch', body: { ...form, script_id: form.script_id ? Number(form.script_id) : null, video_id: form.video_id ? Number(form.video_id) : null }, successMessage: 'Merch oluşturuldu' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Merch Trigger" subtitle="Viral replikten ürün tetikleyici" icon={Gift} />
      <Panel className="p-4 space-y-3">
        <Field label="Başlık"><input className="input text-xs" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
        <Field label="Tür">
          <select className="select text-xs" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
            {['sticker', 'tshirt', 'mug', 'poster'].map((k) => <option key={k} value={k}>{k}</option>)}
          </select>
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Senaryo ID"><input className="input text-xs" value={form.script_id} onChange={(e) => setForm({ ...form, script_id: e.target.value })} /></Field>
          <Field label="Video ID"><input className="input text-xs" value={form.video_id} onChange={(e) => setForm({ ...form, video_id: e.target.value })} /></Field>
        </div>
        <Field label="Görsel URL"><input className="input text-xs" value={form.image_url} onChange={(e) => setForm({ ...form, image_url: e.target.value })} /></Field>
        <Button icon={Gift} onClick={create} loading={mutation.isPending}>Oluştur</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="ID" value={result.id} />
          <StatLine label="Başlık" value={result.title} />
          <StatLine label="Tür" value={result.kind} />
        </Panel>
      )}
    </div>
  )
}

/* ---------- Lo-Fi ---------- */
function LofiTab({ mutation }) {
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/lofi-stream', body: {}, successMessage: 'Komut üretildi' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="24/7 Lo-Fi Stream" subtitle="FFmpeg canlı yayın komutu" icon={Tv} />
      <Panel className="p-4 space-y-3">
        <Button icon={Tv} onClick={run} loading={mutation.isPending}>Komut üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4">
          <p className="label-xs mb-2">FFmpeg Komutu</p>
          <pre className="mono text-[10px] leading-relaxed text-zinc-300 whitespace-pre-wrap break-all bg-black/40 rounded-lg p-3">{result.ffmpeg_command}</pre>
          <p className="mt-2 text-[10px] text-zinc-500">{result.note}</p>
        </Panel>
      )}
    </div>
  )
}

/* ---------- Digest ---------- */
function DigestTab({ mutation }) {
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate({ path: '/api/v3/weekly-digest', body: {}, successMessage: 'Digest üretildi' }, { onSuccess: (res) => setResult(res?.data) })
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Weekly Sunday Digest" subtitle="Haftalık özet ve strateji" icon={Megaphone} />
      <Panel className="p-4 space-y-3">
        <Button icon={Megaphone} onClick={run} loading={mutation.isPending}>Digest üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <p className="text-sm text-zinc-200">{result.summary}</p>
          <p className="text-[10px] text-zinc-500">{result.strategy}</p>
        </Panel>
      )}
    </div>
  )
}
