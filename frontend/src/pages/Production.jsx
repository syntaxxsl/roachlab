import { useState } from 'react'
import {
  Archive, AudioLines, BarChart3, Clapperboard, Copy, DollarSign, FileText, Film, Gauge, Layers,
  Mic, Music, Scissors, ShieldCheck, Sparkles, Timer, Upload, Wand2, Zap,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, SectionHeader, Tabs, cn,
} from '../components/ui'
import { fmtMoney } from '../lib/format'

const TABS = [
  { value: 'assets', label: 'Asset Vault', icon: Archive },
  { value: 'audio', label: 'FFmpeg Mastering', icon: Music },
  { value: 'scrub', label: 'Metadata Scrub', icon: Scissors },
  { value: 'cost', label: 'Smart Cost Router', icon: DollarSign },
  { value: 'sfx', label: 'Text-to-SFX', icon: AudioLines },
  { value: 'voice', label: 'Voice-to-Script', icon: Mic },
  { value: 'kinetic', label: 'Kinetik Altyazı', icon: FileText },
  { value: 'swipe', label: 'Swipe-Away Test', icon: Gauge },
  { value: 'clips', label: 'Klip Yükleme', icon: Upload },
  { value: 'prompts', label: 'AI Promptlar', icon: Film },
]

export default function Production() {
  const { channelId, channel } = useChannel()
  const mutation = useApiMutation()
  const [tab, setTab] = useState('assets')

  if (!channel) return <PageSkeleton />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">ÜRETİM & STÜDYO</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            Prodüksiyon <span className="text-zinc-600">/</span> <span className="text-acid">modüller</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · Faz 2 üretim & stüdyo modülleri</p>
        </div>
      </div>

      <Tabs tabs={TABS} value={tab} onChange={setTab} />

      {tab === 'assets' && <AssetVaultTab mutation={mutation} />}
      {tab === 'audio' && <AudioMasterTab mutation={mutation} />}
      {tab === 'scrub' && <MetadataScrubTab mutation={mutation} />}
      {tab === 'cost' && <CostRouterTab mutation={mutation} />}
      {tab === 'sfx' && <TextToSfxTab mutation={mutation} />}
      {tab === 'voice' && <VoiceToScriptTab mutation={mutation} />}
      {tab === 'kinetic' && <KineticTab mutation={mutation} />}
      {tab === 'swipe' && <SwipeTab mutation={mutation} />}
      {tab === 'clips' && <ClipUploadTab mutation={mutation} />}
      {tab === 'prompts' && <PromptsTab mutation={mutation} />}
    </div>
  )
}

/* ---------------- Asset Vault ---------------- */
function AssetVaultTab({ mutation }) {
  const { data: assets = [], isLoading } = useApi('/api/assets')
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ name: '', kind: 'background', file_url: '', thumbnail_url: '', tags: '' })

  const create = () => {
    mutation.mutate(
      {
        path: '/api/assets',
        body: {
          name: form.name,
          kind: form.kind,
          file_url: form.file_url,
          thumbnail_url: form.thumbnail_url,
          tags_json: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
        },
        successMessage: 'Asset eklendi',
      },
      { onSuccess: () => { setOpen(false); setForm({ name: '', kind: 'background', file_url: '', thumbnail_url: '', tags: '' }) } },
    )
  }

  const reuse = (id) => mutation.mutate({ method: 'PATCH', path: `/api/assets/${id}/reuse`, successMessage: 'Yeniden kullanım sayıldı' })
  const remove = (id) => {
    if (!window.confirm('Asset silinsin mi?')) return
    mutation.mutate({ method: 'DELETE', path: `/api/assets/${id}`, successMessage: 'Asset silindi' })
  }

  return (
    <div className="space-y-4">
      <SectionHeader title="Asset Vault" subtitle="Tekrar kullanılabilir sahne, B-roll ve döngü kasası" icon={Archive}
        actions={<Button size="sm" icon={Archive} onClick={() => setOpen(true)}>Yeni asset</Button>} />
      {isLoading ? <PageSkeleton /> : assets.length === 0 ? (
        <EmptyState icon={Archive} title="Asset yok" description="Sık kullanılan arka plan, B-roll ve döngüleri burada saklayın." />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {assets.map((a) => (
            <Panel key={a.id} className="p-3 space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-[12px] font-semibold text-zinc-100 truncate">{a.name}</p>
                  <p className="text-[9px] text-zinc-500 mt-0.5">{a.kind} · {a.reuse_count || 0} kullanım · {fmtMoney(a.saved_cost_usd || 0, 3)} tasarruf</p>
                </div>
                <Badge tone="zinc">{a.kind}</Badge>
              </div>
              {a.tags_json && Array.isArray(a.tags_json) && a.tags_json.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {a.tags_json.map((t, i) => <Badge key={i} tone="lime">{t}</Badge>)}
                </div>
              )}
              <div className="flex gap-1.5">
                <Button size="xs" variant="secondary" icon={Archive} onClick={() => reuse(a.id)}>Yeniden kullan</Button>
                <Button size="xs" variant="ghost" icon={Archive} onClick={() => remove(a.id)}>Sil</Button>
              </div>
            </Panel>
          ))}
        </div>
      )}
      <Modal open={open} onClose={() => setOpen(false)} title="Yeni Asset" subtitle="Kasaya ekle">
        <div className="space-y-3">
          <Field label="Ad"><input className="input text-xs" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <Field label="Tür">
            <select className="select text-xs" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              {['background', 'broll', 'loop', 'sfx', 'overlay'].map((k) => <option key={k} value={k}>{k}</option>)}
            </select>
          </Field>
          <Field label="Dosya URL"><input className="input text-xs" value={form.file_url} onChange={(e) => setForm({ ...form, file_url: e.target.value })} /></Field>
          <Field label="Thumbnail URL"><input className="input text-xs" value={form.thumbnail_url} onChange={(e) => setForm({ ...form, thumbnail_url: e.target.value })} /></Field>
          <Field label="Etiketler (virgülle)"><input className="input text-xs" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} /></Field>
        </div>
        <div className="mt-5 flex justify-end gap-2 border-t border-white/[0.08] pt-4">
          <Button variant="ghost" onClick={() => setOpen(false)}>İptal</Button>
          <Button icon={Archive} onClick={create} loading={mutation.isPending} disabled={!form.name}>Ekle</Button>
        </div>
      </Modal>
    </div>
  )
}

/* ---------------- Audio Mastering ---------------- */
function AudioMasterTab({ mutation }) {
  const [form, setForm] = useState({ voice_track: 'voice.wav', music_track: 'music.wav', duck_db: -12, target_lufs: -14 })
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/audio-master', body: form, successMessage: 'FFmpeg komutu üretildi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="FFmpeg Audio Mastering / Ducking" subtitle="Ses ducking + LUFS normalizasyon filtre zinciri" icon={Music} />
      <Panel className="p-4 space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Ses izi (voice)"><input className="input text-xs" value={form.voice_track} onChange={(e) => setForm({ ...form, voice_track: e.target.value })} /></Field>
          <Field label="Müzik izi"><input className="input text-xs" value={form.music_track} onChange={(e) => setForm({ ...form, music_track: e.target.value })} /></Field>
          <Field label="Duck dB"><input type="number" className="input text-xs" value={form.duck_db} onChange={(e) => setForm({ ...form, duck_db: Number(e.target.value) })} /></Field>
          <Field label="Hedef LUFS"><input type="number" className="input text-xs" value={form.target_lufs} onChange={(e) => setForm({ ...form, target_lufs: Number(e.target.value) })} /></Field>
        </div>
        <Button icon={Music} onClick={run} loading={mutation.isPending}>Komut üret</Button>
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

/* ---------------- Metadata Scrub ---------------- */
function MetadataScrubTab({ mutation }) {
  const [title, setTitle] = useState('')
  const [tags, setTags] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/metadata-scrub', body: { title, tags: tags.split(',').map((t) => t.trim()).filter(Boolean) }, successMessage: 'Metadata temizlendi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Metadata Scrubber" subtitle="AI izleri ve meta veri temizliği" icon={Scissors} />
      <Panel className="p-4 space-y-3">
        <Field label="Başlık"><input className="input text-xs" value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
        <Field label="Etiketler (virgülle)"><input className="input text-xs" value={tags} onChange={(e) => setTags(e.target.value)} /></Field>
        <Button icon={Scissors} onClick={run} loading={mutation.isPending}>Temizle</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <div className="grid gap-3 sm:grid-cols-2">
            <div><p className="label-xs">Orijinal başlık</p><p className="mt-1 text-xs text-zinc-300">{result.original_title || '—'}</p></div>
            <div><p className="label-xs">Temizlenmiş başlık</p><p className="mt-1 text-xs text-acid">{result.scrubbed_title || '—'}</p></div>
          </div>
          <div><p className="label-xs">Kaldırılan alanlar</p><div className="mt-1 flex flex-wrap gap-1">{(result.removed_fields || []).map((f, i) => <Badge key={i} tone="red">{f}</Badge>)}</div></div>
          <p className="text-[10px] text-zinc-500">{result.note}</p>
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Smart Cost Router ---------------- */
function CostRouterTab({ mutation }) {
  const [task, setTask] = useState('script')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/cost-route', body: { task }, successMessage: 'Maliyet rotası hesaplandı' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Smart Cost Router" subtitle="Görev başına en uygun sağlayıcı önerisi" icon={DollarSign} />
      <Panel className="p-4 space-y-3">
        <Field label="Görev">
          <select className="select text-xs" value={task} onChange={(e) => setTask(e.target.value)}>
            {['script', 'tts', 'video', 'sfx', 'image'].map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </Field>
        <Button icon={DollarSign} onClick={run} loading={mutation.isPending}>Rota hesapla</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-3">
              <p className="label-xs">Önerilen</p>
              <p className="mt-1 text-sm font-bold text-acid">{result.recommendation?.provider}</p>
              <p className="mt-1 text-[10px] text-zinc-500">${result.recommendation?.cost_per_call} · kalite {result.recommendation?.quality}</p>
            </div>
          </div>
          <div>
            <p className="label-xs mb-1">Alternatifler</p>
            <div className="space-y-1">
              {(result.alternatives || []).map((a, i) => (
                <div key={i} className="flex items-center justify-between rounded-lg border border-white/[0.06] bg-white/[0.02] px-2 py-1.5 text-[10px]">
                  <span className="text-zinc-300">{a.provider}</span>
                  <span className="mono text-zinc-500">${a.cost_per_call} · {a.quality}</span>
                </div>
              ))}
            </div>
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Text-to-SFX ---------------- */
function TextToSfxTab({ mutation }) {
  const [action, setAction] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/text-to-sfx', body: { action }, successMessage: 'SFX üretildi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Text-to-SFX" subtitle="Metin açıklamasından ses efekti" icon={AudioLines} />
      <Panel className="p-4 space-y-3">
        <Field label="Eylem / açıklama"><input className="input text-xs" value={action} onChange={(e) => setAction(e.target.value)} placeholder="ıslak fayansa düşen terlik" /></Field>
        <Button icon={AudioLines} onClick={run} loading={mutation.isPending}>Üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Eylem" value={result.action} />
          <StatLine label="SFX URL" value={result.sfx_url} />
          <StatLine label="Süre" value={`${result.duration_sec}s`} />
          <StatLine label="Sağlayıcı" value={result.provider} />
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Voice-to-Script ---------------- */
function VoiceToScriptTab({ mutation }) {
  const [seed, setSeed] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/voice-to-script', body: { seed_text: seed }, successMessage: 'Senaryo taslağı üretildi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Voice-to-Script" subtitle="Ses transkriptinden storyboard" icon={Mic} />
      <Panel className="p-4 space-y-3">
        <Field label="Transkript / tohum"><textarea className="input text-xs resize-none" rows={3} value={seed} onChange={(e) => setSeed(e.target.value)} /></Field>
        <Button icon={Mic} onClick={run} loading={mutation.isPending}>Dönüştür</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <p className="label-xs mb-2">Storyboard</p>
          <div className="space-y-1.5">
            {(result.storyboard || []).map((s, i) => (
              <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                <div className="flex items-center gap-2">
                  <Badge tone="lime">{s.shot_no}</Badge>
                  <span className="text-[9px] text-zinc-500">{s.time}</span>
                  <Badge tone="zinc">{s.sfx}</Badge>
                </div>
                <p className="mt-1 text-[11px] text-zinc-200">{s.dialogue}</p>
                <p className="mt-0.5 text-[9px] text-zinc-500">{s.visual}</p>
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Kinetic Subtitles ---------------- */
function KineticTab({ mutation }) {
  const [text, setText] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/kinetic-subtitles', body: { text }, successMessage: 'Kinetik altyazı üretildi' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Kelime Bazlı Kinetik Altyazı" subtitle="Kelime kelime zamanlama + vurgu" icon={FileText} />
      <Panel className="p-4 space-y-3">
        <Field label="Metin"><textarea className="input text-xs resize-none" rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder="Bu bir tuzak mı?" /></Field>
        <Button icon={FileText} onClick={run} loading={mutation.isPending}>Üret</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2">
          <StatLine label="Kelime sayısı" value={result.word_count} />
          <StatLine label="Toplam süre" value={`${result.total_sec}s`} />
          <div className="mt-2 flex flex-wrap gap-1.5">
            {(result.timing || []).map((t, i) => (
              <span key={i} className={cn('rounded-md border px-2 py-1 text-[11px] font-semibold', t.emphasis ? 'border-acid/40 bg-acid/15 text-acid' : 'border-white/10 bg-white/[0.04] text-zinc-300')}>
                {t.word} <span className="mono text-[8px] text-zinc-500">{t.start}-{t.end}</span>
              </span>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Swipe-Away Simulator ---------------- */
function SwipeTab({ mutation }) {
  const [shots, setShots] = useState('')
  const [result, setResult] = useState(null)
  const run = () => {
    mutation.mutate(
      { path: '/api/v3/swipe-test', body: { shots: shots.split(',').map((s) => s.trim()).filter(Boolean) }, successMessage: 'Swipe test tamamlandı' },
      { onSuccess: (res) => setResult(res?.data) },
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Yayın Öncesi Swipe-Away Simülatörü" subtitle="Profil bazlı düşme saniyesi ve neden" icon={Gauge} />
      <Panel className="p-4 space-y-3">
        <Field label="Kareler (virgülle)"><input className="input text-xs" value={shots} onChange={(e) => setShots(e.target.value)} placeholder="hook, tempo, görsel" /></Field>
        <Button icon={Gauge} onClick={run} loading={mutation.isPending}>Test et</Button>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-3">
          <StatLine label="Ortalama düşme saniyesi" value={`${result.avg_drop_second}s`} />
          <div className="space-y-1.5">
            {(result.report || []).map((r, i) => (
              <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-zinc-200">{r.profile}</span>
                  <Badge tone={r.drop_second >= 7 ? 'lime' : r.drop_second >= 4 ? 'amber' : 'red'}>{r.drop_second}s</Badge>
                </div>
                <p className="mt-1 text-[10px] text-zinc-500">{r.reason} · tamamlanma %{r.completion_pct}</p>
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}

/* ---------------- Clip Upload ---------------- */
function ClipUploadTab({ mutation }) {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [clips, setClips] = useState([])

  const handleChange = (e) => {
    setFile(e.target.files[0])
    setResult(null)
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const res = await fetch('/api/videos/upload', {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('roachlab.token') || ''}` },
        body: formData,
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Yükleme başarısız')
      setResult(data)
      setClips((prev) => [data, ...prev])
      setFile(null)
    } catch (err) {
      alert(err.message)
    } finally {
      setUploading(false)
    }
  }

  const copyUrl = (url) => {
    navigator.clipboard.writeText(url)
    alert('Klip URL panoya kopyalandı: ' + url)
  }

  return (
    <div className="space-y-4">
      <SectionHeader title="Video Klip Yükleme" subtitle="Dışarıdan ürettiğiniz 9:16 .mp4/.mov klipleri FFmpeg montajına hazırlayın" icon={Upload} />
      <Panel className="p-4 space-y-3">
        <form onSubmit={handleUpload} className="space-y-3">
          <Field label="Video dosyası (.mp4/.mov/.m4v/.webm)">
            <input type="file" className="input text-xs" accept=".mp4,.mov,.m4v,.webm" onChange={handleChange} />
          </Field>
          <Button type="submit" icon={Upload} loading={uploading} disabled={!file || uploading}>Klipi Yükle</Button>
        </form>
      </Panel>
      {result && (
        <Panel className="p-4 space-y-2 border-l-2 border-acid bg-acid/[0.05]">
          <p className="label-xs mb-1">Yüklenen klip</p>
          <div className="space-y-1">
            <div className="flex items-center justify-between text-[10px]">
              <span className="text-zinc-300">Dosya</span><span className="mono text-zinc-100">{result.filename}</span>
            </div>
            <div className="flex items-center justify-between text-[10px]">
              <span className="text-zinc-300">Boyut</span><span className="mono text-zinc-100">{result.size_bytes} bayt</span>
            </div>
            <div className="flex items-center justify-between text-[10px]">
              <span className="text-zinc-300">URL</span>
              <div className="flex items-center gap-1">
                <span className="mono text-xs text-acid truncate max-w-xs">{result.url}</span>
                <Button size="xs" icon={Copy} onClick={() => copyUrl(result.url)}>Kopyala</Button>
              </div>
            </div>
          </div>
        </Panel>
      )}
      <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
        <p className="label-xs mb-2">Yüklü klipler (son 10)</p>
        {clips.length === 0 ? (
          <p className="text-[10px] text-zinc-500">Henüz klip yüklenmedi.</p>
        ) : (
          <div className="space-y-1">
            {clips.slice(0, 10).map((c, i) => (
              <div key={i} className="flex items-center justify-between rounded-lg border border-white/[0.05] bg-white/[0.02] px-2 py-1.5 text-[10px]">
                <span className="mono text-zinc-300 truncate max-w-xs">{c.filename}</span>
                <span className="text-zinc-500">{c.size_bytes} bayt</span>
                <Button size="xs" icon={Copy} onClick={() => copyUrl(c.url)}>URL</Button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

/* ---------------- AI Prompts ---------------- */
function PromptsTab({ mutation }) {
  const [videoId, setVideoId] = useState('')
  const [prompts, setPrompts] = useState([])
  const [loading, setLoading] = useState(false)

  const fetchPrompts = async () => {
    if (!videoId) return
    setLoading(true)
    try {
      const res = await fetch(`/api/videos/${videoId}/prompts`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('roachlab.token') || ''}` },
      })
      if (!res.ok) throw new Error('Promptlar alınamadı')
      const data = await res.json()
      setPrompts(data.prompts || [])
    } catch (err) {
      alert(err.message)
    } finally {
      setLoading(false)
    }
  }

  const copyPrompt = (text) => {
    navigator.clipboard.writeText(text)
    alert('Prompt panoya kopyalandı')
  }

  return (
    <div className="space-y-4">
      <SectionHeader title="AI Video Promptları" subtitle="Kling / Hailuo / PixVerse uyumlu 9:16 sahneler; tek tıkla kopyalayın" icon={Film} />
      <Panel className="p-4 space-y-3">
        <Field label="Video ID">
          <input className="input text-xs" type="number" value={videoId} onChange={(e) => setVideoId(e.target.value)} placeholder="Örn. 42" />
        </Field>
        <div className="flex gap-2">
          <Button icon={Film} onClick={fetchPrompts} loading={loading} disabled={!videoId || loading}>Promptları Getir</Button>
        </div>
      </Panel>
      {prompts.length > 0 && (
        <Panel className="p-4 space-y-2">
          <p className="label-xs mb-2">Üretilen sahneler</p>
          <div className="space-y-1">
            {prompts.map((p, i) => (
              <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                <div className="flex items-center justify-between mb-1">
                  <Badge tone="lime">{i + 1}</Badge>
                  <span className="text-[9px] text-zinc-500">Kling/Hailuo/PixVerse uyumlu</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="mono text-xs text-zinc-200 break-words">{p}</span>
                  <Button size="xs" icon={Copy} onClick={() => copyPrompt(p)}>Kopyala</Button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}
