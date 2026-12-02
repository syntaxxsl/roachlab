import { useEffect, useState } from 'react'
import {
  Archive, AudioLines, BarChart3, Clapperboard, Copy, DollarSign, FileText, Film, Gauge, Layers,
  Mic, Music, Scissors, ShieldCheck, Share, Sparkles, Timer, Upload, Wand2, Zap,
} from 'lucide-react'
import { useChannel } from '../components/ChannelContext'
import { useApi, useApiMutation } from '../lib/api'
import {
  Badge, Button, EmptyState, Field, Modal, PageSkeleton, Panel, SectionHeader, Tabs, cn,
} from '../components/ui'
import { fmtMoney } from '../lib/format'
import VideoPreview from '../components/VideoPreview'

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
  { value: 'quick', label: 'Hızlı Üretim', icon: Zap },
]

function QuickProductionWizard({ mutation }) {
  const [videoId, setVideoId] = useState('')
  const [kinetic, setKinetic] = useState(true)
  const [sfx, setSfx] = useState(true)
  const handleStart = () => {
    if (!videoId) {
      alert('Video ID girin')
      return
    }
    mutation.mutate(
      {
        method: 'POST',
        path: `/api/videos/${videoId}/render`,
        body: { kinetic, sfx },
        successMessage: 'Render başlatıldı (kinetik + SFX)',
      },
      { onSuccess: (res) => alert(res?.data?.message || 'Render başladı') }
    )
  }
  return (
    <div className="space-y-4">
      <SectionHeader title="Hızlı Üretim Sihirbazı" subtitle="Senaryo → Prompt → Klip → TTS + Kinetik Altyazı + SFX → MP4" icon={Zap} />
      <Panel className="p-4 space-y-3">
        <Field label="Video ID">
          <input
            type="number"
            className="input text-xs"
            value={videoId}
            onChange={(e) => setVideoId(e.target.value)}
            placeholder="Render edilecek video ID"
          />
        </Field>
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-xs text-zinc-300">
            <input type="checkbox" checked={kinetic} onChange={(e) => setKinetic(e.target.checked)} />
            Kinetik Altyazı (Açık)
          </label>
          <label className="flex items-center gap-2 text-xs text-zinc-300">
            <input type="checkbox" checked={sfx} onChange={(e) => setSfx(e.target.checked)} />
            Otomatik SFX (Açık)
          </label>
        </div>
        <Button icon={Zap} onClick={handleStart} loading={mutation.isPending}>
          Hızlı Üretim Başla
        </Button>
      </Panel>
    </div>
  )
}

function ClipUploadTab({ mutation }) {
  const [file, setFile] = useState(null);
  const handleUpload = async (e) => {
    e.preventDefault();
    if (file) {
      const formData = new FormData();
      formData.append('file', file);
      await mutation.mutate({ body: formData, successMessage: 'Klip yüklendi' });
    }
  };
  return (
    <div className="space-y-3">
      <Button icon={Upload} onClick={() => setFile(null)} className="mb-2">Yenile</Button>
      <input type="file" accept="video/*" onChange={e => setFile(e.target.files[0])} className="mb-2" />
      <Button icon={Upload} onClick={handleUpload} className="mt-2">
        Yükle ve İşle
      </Button>
    </div>
  );
}

function PromptsTab({ mutation }) {
  const [prompts, setPrompts] = useState([]);
  const [videoId, setVideoId] = useState('');

  const copyPrompt = (text) => {
    navigator.clipboard.writeText(text);
  };

  const copyLink = (text) => {
    navigator.clipboard.writeText(text);
  };

  const fetchPrompts = async () => {
    if (!videoId) {
      alert('Önce bir Video ID girin.');
      return;
    }
    const data = await mutation.mutate({ path: `/api/videos/${videoId}/prompts`, successMessage: 'Yükleniyor...' });
    setPrompts(data?.data?.prompts || []);
  };

  return (
    <div className="p-4 space-y-2">
      <div className="flex items-center gap-2">
        <input
          type="number"
          className="input text-xs flex-1"
          value={videoId}
          onChange={(e) => setVideoId(e.target.value)}
          placeholder="Video ID"
        />
        <Button icon={Copy} onClick={fetchPrompts} className="mb-2">Prompts Al</Button>
      </div>
      {prompts.length === 0 ? (
        <EmptyState title="Prompts yok" description="Bir video ID girin ve 'Prompts Al' düğmesine tıklayın." />
      ) : (
        <div className="space-y-1">
          {prompts.map((p, i) => (
            <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
              <div className="flex items-center justify-between mb-1">
                <Badge tone="lime">{i + 1}</Badge>
                <span className="text-[9px] text-zinc-500">Kling/Hailuo/PixVerse uyumlu</span>
              </div>
              <div className="flex items-center gap-1">
                <Button size="xs" icon={Copy} onClick={() => copyPrompt(p)} className="mr-1">
                  Kopyala
                </Button>
                <Button size="xs" icon={Share} onClick={() => copyLink(p)} className="ml-1">
                  Paylaş
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function Production() {
  const { channelId, channel, isLoading, isError, error } = useChannel()
  const mutation = useApiMutation()
  const [tab, setTab] = useState('assets')
  const [latestVideoId, setLatestVideoId] = useState<number | null>(null)
  const { data: videos, isLoading: videosLoading } = useApi(
    channelId ? `/api/videos?channel_id=${channelId}` : null,
    { enabled: !!channelId }
  )

  useEffect(() => {
    if (videos && videos.length > 0) {
      setLatestVideoId(videos[0].id)
    } else {
      setLatestVideoId(null)
    }
  }, [videos])

  if (isLoading) return <PageSkeleton />

  if (isError || !channel) {
    return (
      <div className="p-6 text-center">
        <EmptyState
          title={isError ? 'Kanallar yüklenemedi' : 'Kanal bulunamadı'}
          description={
            isError
              ? (error?.message || 'API isteği başarısız oldu. Lütfen tekrar giriş yapın.')
              : 'Henüz hiç kanal tanımlanmamış. Ayarlar sayfasından bir kanal ekleyin.'
          }
          action={
            isError ? (
              <Button onClick={() => window.location.reload()} variant="destructive">
                Tekrar Dene
              </Button>
            ) : undefined
          }
        />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-xs">ÜRETİM & STÜDYO</p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-500">
            Prodüksiyon <span className="text-zinc-600">/</span> <span className="text-acid">modüller</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-500">{channel.name} · Faz 2 üretim & stüdyo modülleri</p>
        </div>
      </div>

      {latestVideoId && (
        <VideoPreview videoId={latestVideoId} className="max-w-[360px] mx-auto" />
      )}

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
      {tab === 'quick' && <QuickProductionWizard mutation={mutation} />}
    </div>
  )
}