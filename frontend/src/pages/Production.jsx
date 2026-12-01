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
  { value: 'quick', label: 'Hızlı Üretim', icon: Zap },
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
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-500">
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
      {tab === 'quick' && <QuickProductionWizard mutation={mutation} />}
    </div>
  )
}