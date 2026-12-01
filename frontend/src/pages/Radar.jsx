import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowUpRight, Eye, Heart, MessageCircle, Music2, Plus, Radar as RadarIcon, ScanLine,
  Share2, Sparkles, Trash2, TrendingUp, Wand2, Zap, X,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, Progress, Stat, Tabs, Toggle, cn,
} from '../components/ui'
import { fmtCompact, fmtInt, platformLabel, timeAgo } from '../lib/format'

const MECHANICS = [
  { slug: 'ton_kirilmasi', label: 'Ton Kırılması' },
  { slug: 'ters_kose', label: 'Ters Köşe' },
  { slug: 'sert_cikis', label: 'Sert Çıkış' },
  { slug: 'absurt_ikna', label: 'Absürt İkna' },
  { slug: 'kendi_kendini_baltalama', label: 'Kendini Baltalama' },
  { slug: 'sahte_jargon', label: 'Sahte Jargon' },
  { slug: 'pasif_agresif', label: 'Pasif Agresif' },
]

export default function RadarPage() {
  const { channelId } = useChannel()
  const navigate = useNavigate()
  const { data = [], isLoading } = useApi('/api/radar')
  const mutation = useApiMutation()
  const [tab, setTab] = useState('all')
  const [addOpen, setAddOpen] = useState(false)
  const [form, setForm] = useState({
    platform: 'tiktok', creator_handle: '@yeni_creator', caption_text: '',
    transcript_or_hook: '', views: 500000, likes: 40000, comments: 1200, shares: 3000,
    detected_mechanic: 'ton_kirilmasi', is_trending_sound: false,
  })

  const filtered = useMemo(() => {
    if (tab === 'all') return data
    if (tab === 'trending') return data.filter((item) => item.is_trending_sound)
    return data.filter((item) => item.status === tab)
  }, [data, tab])

  const stats = useMemo(() => {
    const trending = data.filter((i) => i.is_trending_sound).length
    const adapted = data.filter((i) => i.status === 'adapted').length
    const avgVelocity = data.length ? data.reduce((a, b) => a + b.velocity_score, 0) / data.length : 0
    const reach = data.reduce((a, b) => a + b.views, 0)
    return { trending, adapted, avgVelocity, reach }
  }, [data])

  const adapt = (item) => {
    mutation.mutate(
      { path: `/api/radar/${item.id}/adapt`, body: { channel_id: channelId }, successMessage: 'Trend böcek dünyasına uyarlandı' },
      {
        onSuccess: (res) => {
          if (res?.data?.script_id) navigate(`/studio?script=${res.data.script_id}`)
        },
      },
    )
  }

  const convert = (item) => {
    mutation.mutate({ path: `/api/radar/${item.id}/convert`, successMessage: 'Kalıp kasasına eklendi' })
  }

  const ignore = (item) => {
    mutation.mutate({ path: `/api/radar/${item.id}?status=ignored`, method: 'PATCH', successMessage: 'Radar kaydı yoksayıldı' })
  }

  const remove = (item) => {
    if (!confirm(`"${item.caption_text.slice(0, 50)}" radar kaydı silinsin mi?`)) return
    mutation.mutate({ path: `/api/radar/${item.id}`, method: 'DELETE', successMessage: 'Kayıt silindi' })
  }

  const addManual = () => {
    mutation.mutate(
      { path: '/api/radar', body: form, successMessage: 'Manuel trend eklendi' },
      { onSuccess: () => setAddOpen(false) },
    )
  }

  if (isLoading) return <PageSkeleton />

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">TREND HIJACK MOTORU</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-50">Sosyal medya radarı</h1>
          <p className="mt-1 text-xs text-zinc-500">Yükselen formatı böcek dünyasına çevir; kalıp kasasını besle.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" icon={Plus} onClick={() => setAddOpen(true)}>Manuel ekle</Button>
          <Button size="sm" icon={ScanLine} loading={mutation.isPending} onClick={() => mutation.mutate({ path: '/api/radar/scan', successMessage: 'Radar tarandı' })}>
            Radar tara
          </Button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Radar Kaydı" value={fmtInt(data.length)} hint={`${filtered.length} filtrede`} icon={RadarIcon} />
        <Stat label="Trend Ses" value={fmtInt(stats.trending)} hint="Kullanılabilir ses formatı" icon={Music2} tone="amber" />
        <Stat label="Ortalama İvme" value={`${stats.avgVelocity.toFixed(1)}x`} hint="6 saatlik görüntülenme çarpanı" icon={TrendingUp} tone="sky" />
        <Stat label="Toplam Erişim" value={fmtCompact(stats.reach)} hint={`${stats.adapted} senaryoya dönüştü`} icon={Eye} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs
          value={tab}
          onChange={setTab}
          tabs={[
            { id: 'all', label: 'Tümü', count: data.length },
            { id: 'new', label: 'Yeni', count: data.filter((i) => i.status === 'new').length },
            { id: 'trending', label: 'Trend ses', count: data.filter((i) => i.is_trending_sound).length },
            { id: 'adapted', label: 'Uyarlandı', count: stats.adapted },
            { id: 'converted', label: 'Kalıba döndü', count: data.filter((i) => i.status === 'converted').length },
          ]}
        />
        <span className="text-[10px] text-zinc-600">TikTok · Reels · Shorts tek radar</span>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={RadarIcon}
          title="Radarda kayıt yok"
          description="Tarama başlat veya manuel bir trend ekle. Trendler burada biriktiğinde tek tıkla böcek dünyasına uyarlanır."
          action={<Button size="sm" icon={ScanLine} onClick={() => mutation.mutate({ path: '/api/radar/scan' })}>İlk taramayı yap</Button>}
        />
      ) : (
        <div className="grid gap-3 xl:grid-cols-2">
          {filtered.map((item) => (
            <Panel key={item.id} className="group p-4 transition hover:border-white/20">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Badge tone={item.platform === 'tiktok' ? 'lime' : item.platform === 'instagram_reels' ? 'violet' : 'red'}>
                    {platformLabel(item.platform)}
                  </Badge>
                  {item.is_trending_sound && <Badge tone="amber" dot>trend ses</Badge>}
                  <Badge tone={item.status === 'new' ? 'sky' : item.status === 'adapted' ? 'lime' : 'zinc'}>{item.status}</Badge>
                </div>
                <div className="flex items-center gap-1">
                  <a href={item.source_url} target="_blank" rel="noreferrer" className="rounded-lg p-1.5 text-zinc-600 hover:bg-white/5 hover:text-zinc-200" title="Kaynağı aç">
                    <ArrowUpRight size={14} />
                  </a>
                  <button onClick={() => remove(item)} className="rounded-lg p-1.5 text-zinc-600 hover:bg-crimson/10 hover:text-crimson" title="Sil">
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>

              <div className="mt-3 flex items-center justify-between gap-2">
                <p className="mono text-[10px] text-zinc-500">{item.creator_handle}</p>
                <span className="mono text-[9px] text-zinc-600">{timeAgo(item.created_at)}</span>
              </div>
              <p className="mt-1.5 line-clamp-2 font-display text-[13.5px] font-semibold leading-snug text-zinc-100">{item.caption_text}</p>
              <p className="mt-1.5 line-clamp-2 text-[10.5px] leading-relaxed text-zinc-500">{item.transcript_or_hook}</p>

              <div className="mono mt-3 grid grid-cols-4 gap-1.5 rounded-xl border border-white/[0.06] bg-white/[0.02] p-2.5 text-[9.5px] text-zinc-500">
                {[
                  { icon: Eye, value: item.views },
                  { icon: Heart, value: item.likes },
                  { icon: MessageCircle, value: item.comments },
                  { icon: Share2, value: item.shares },
                ].map(({ icon: Icon, value }, index) => (
                  <div key={index} className="flex items-center gap-1">
                    <Icon size={11} className="text-zinc-600" />
                    {fmtCompact(value)}
                  </div>
                ))}
              </div>

              <div className="mt-3 flex items-center gap-2">
                <Zap size={12} className="text-acid" />
                <span className="text-[9px] uppercase tracking-wider text-zinc-600">ivme</span>
                <div className="flex-1"><Progress value={(item.velocity_score / 5) * 100} tone={item.velocity_score >= 2 ? 'lime' : 'amber'} /></div>
                <span className="mono text-[10px] font-semibold text-acid">{item.velocity_score.toFixed(1)}x</span>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-1.5">
                <span className="chip"><Sparkles size={10} className="text-violet-300" />{MECHANICS.find((m) => m.slug === item.detected_mechanic)?.label || item.detected_mechanic || '—'}</span>
                <span className="ml-auto flex gap-1.5">
                  <Button size="xs" variant="ghost" icon={X} onClick={() => ignore(item)}>Yoksay</Button>
                  <Button size="xs" variant="secondary" icon={Wand2} onClick={() => convert(item)} loading={mutation.isPending}>Kalıba dönüştür</Button>
                  <Button size="xs" icon={Sparkles} onClick={() => adapt(item)} loading={mutation.isPending}>Böcek dünyasına uyarla</Button>
                </span>
              </div>
            </Panel>
          ))}
        </div>
      )}

      <Modal
        open={addOpen}
        onClose={() => setAddOpen(false)}
        title="Manuel trend ekle"
        subtitle="Gördüğün bir trendi radara kaydet; motor ivmesini ölçer."
        footer={
          <>
            <Button variant="ghost" onClick={() => setAddOpen(false)}>Vazgeç</Button>
            <Button onClick={addManual} loading={mutation.isPending} icon={Plus}>Radara ekle</Button>
          </>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Platform">
            <select className="select" value={form.platform} onChange={(e) => setForm({ ...form, platform: e.target.value })}>
              <option value="tiktok">TikTok</option>
              <option value="instagram_reels">Instagram Reels</option>
              <option value="youtube_shorts">YouTube Shorts</option>
            </select>
          </Field>
          <Field label="Yaratıcı">
            <input className="input" value={form.creator_handle} onChange={(e) => setForm({ ...form, creator_handle: e.target.value })} />
          </Field>
          <Field label="Başlık / açıklama" className="sm:col-span-2">
            <input className="input" placeholder="Gece 3'te mutfakta bir şey gördüm…" value={form.caption_text} onChange={(e) => setForm({ ...form, caption_text: e.target.value })} />
          </Field>
          <Field label="Kanca / transkript" className="sm:col-span-2">
            <textarea className="input min-h-[70px]" value={form.transcript_or_hook} onChange={(e) => setForm({ ...form, transcript_or_hook: e.target.value })} />
          </Field>
          <Field label="İzlenme"><input type="number" className="input mono" value={form.views} onChange={(e) => setForm({ ...form, views: Number(e.target.value) })} /></Field>
          <Field label="Beğeni"><input type="number" className="input mono" value={form.likes} onChange={(e) => setForm({ ...form, likes: Number(e.target.value) })} /></Field>
          <Field label="Yorum"><input type="number" className="input mono" value={form.comments} onChange={(e) => setForm({ ...form, comments: Number(e.target.value) })} /></Field>
          <Field label="Paylaşım"><input type="number" className="input mono" value={form.shares} onChange={(e) => setForm({ ...form, shares: Number(e.target.value) })} /></Field>
          <Field label="Tespit edilen mekanik" className="sm:col-span-2">
            <select className="select" value={form.detected_mechanic} onChange={(e) => setForm({ ...form, detected_mechanic: e.target.value })}>
              {MECHANICS.map((m) => <option key={m.slug} value={m.slug}>{m.label}</option>)}
            </select>
          </Field>
          <div className="sm:col-span-2 rounded-xl border border-white/[0.08] bg-white/[0.02] p-3">
            <Toggle checked={form.is_trending_sound} onChange={(v) => setForm({ ...form, is_trending_sound: v })} label="Trend ses" description="Bu ses formatı çalınabilir/kopyalanabilir." />
          </div>
        </div>
      </Modal>
    </div>
  )
}
