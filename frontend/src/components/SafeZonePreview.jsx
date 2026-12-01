import { useState } from 'react'
import { Heart, MessageCircle, Share2, Bookmark, Music2, Search, Eye, ShieldCheck, ShieldAlert } from 'lucide-react'
import { Badge, cn } from './ui'

const SCENE_STYLES = [
  { bg: 'from-[#2b1d0c] via-[#171006] to-[#09090B]', accent: '#F59E0B' },
  { bg: 'from-[#04211d] via-[#061412] to-[#09090B]', accent: '#2DD4BF' },
  { bg: 'from-[#071a2b] via-[#07111b] to-[#09090B]', accent: '#38BDF8' },
  { bg: 'from-[#1c2409] via-[#101505] to-[#09090B]', accent: '#A3E635' },
  { bg: 'from-[#221326] via-[#140b17] to-[#09090B]', accent: '#C084FC' },
]

function sceneIndex(environment = '') {
  const s = environment.toLowerCase()
  if (s.includes('gider') || s.includes('banyo')) return 1
  if (s.includes('buzdolabı')) return 2
  if (s.includes('priz')) return 3
  if (s.includes('kiler')) return 4
  return 0
}

export default function SafeZonePreview({ script, shotIndex = 0, className }) {
  const [safeZone, setSafeZone] = useState(true)
  const shots = script?.shots_json || []
  const shot = shots[Math.min(shotIndex, Math.max(0, shots.length - 1))] || null
  const subtitle = shot?.dialogue || script?.hook_0_2s || 'Altyazı burada görünecek.'
  const environment = script?.environment_name || 'Gece Yarısı Mutfak Tezgahı'
  const style = SCENE_STYLES[sceneIndex(environment)]
  const percent = shots.length ? Math.round(((shotIndex + 1) / shots.length) * 100) : 0
  const words = subtitle.replace(/\s+/g, ' ').trim().split(' ')
  const isLong = words.length > 12

  return (
    <div className={cn('panel p-3', className)}>
      <div className="mb-2.5 flex items-center justify-between gap-2 px-0.5">
        <div className="flex items-center gap-1.5">
          <Eye size={13} className="text-acid" />
          <p className="text-[11px] font-semibold text-zinc-300">TikTok Safe-Zone Önizleme</p>
        </div>
        <button
          onClick={() => setSafeZone((v) => !v)}
          className={cn(
            'rounded-full border px-2 py-0.5 text-[9px] font-semibold transition',
            safeZone ? 'border-acid/30 bg-acid/10 text-acid' : 'border-white/10 bg-white/[0.04] text-zinc-500',
          )}
        >
          {safeZone ? 'Katman açık' : 'Katman kapalı'}
        </button>
      </div>

      <div className="relative mx-auto aspect-[9/16] w-full max-w-[290px] overflow-hidden rounded-[26px] border-[3px] border-zinc-800 bg-black shadow-[0_20px_60px_-20px_rgba(0,0,0,.9)]">
        <div className={cn('absolute inset-0 bg-gradient-to-b', style.bg)} />
        <div className="absolute inset-0 opacity-[0.16] hairline-grid" />
        <div className="absolute -left-16 top-16 h-48 w-48 rounded-full blur-[52px]" style={{ background: style.accent, opacity: 0.28 }} />
        <div className="absolute -right-10 bottom-24 h-40 w-40 rounded-full blur-[48px] bg-amber/10" />

        <div className="absolute left-0 right-0 top-0 z-20 flex items-center justify-between px-4 pt-2.5 text-[8px] font-semibold text-white/85">
          <span className="mono">00:13</span>
          <div className="flex items-center gap-1">
            <span className="h-1 w-2.5 rounded-sm bg-white/80" />
            <span className="h-1 w-2.5 rounded-sm bg-white/80" />
            <span className="h-1.5 w-3.5 rounded-sm border border-white/70" />
          </div>
        </div>

        {safeZone && (
          <div className="absolute left-0 right-0 top-7 z-20 flex items-center justify-center gap-4 text-[9px] font-semibold">
            <span className="text-white/45">Takip Et</span>
            <span className="relative pb-1 text-white">
              Senin İçin
              <span className="absolute -bottom-0.5 left-1/2 h-0.5 w-6 -translate-x-1/2 rounded-full bg-white" />
            </span>
            <Search size={12} className="ml-1 text-white/80" />
          </div>
        )}

        <div className="absolute inset-x-0 top-[23%] z-10 flex flex-col items-center px-5 text-center">
          <span className="mono rounded-full border border-white/15 bg-black/35 px-2 py-0.5 text-[7.5px] uppercase tracking-[0.16em] text-white/65 backdrop-blur">
            {environment}
          </span>
          <div className="relative mt-4 h-28 w-28">
            <div className="absolute inset-0 rounded-full blur-2xl" style={{ background: style.accent, opacity: 0.25 }} />
            <svg viewBox="0 0 120 140" className="relative h-full w-full drop-shadow-[0_10px_14px_rgba(0,0,0,.55)]">
              <path d="M42 30 Q34 10 22 4" stroke={style.accent} strokeWidth="3.2" fill="none" strokeLinecap="round" opacity=".9" />
              <path d="M78 30 Q86 10 98 4" stroke={style.accent} strokeWidth="3.2" fill="none" strokeLinecap="round" opacity=".9" />
              <ellipse cx="60" cy="80" rx="33" ry="42" fill={style.accent} opacity=".92" />
              <ellipse cx="60" cy="88" rx="21" ry="28" fill="#0B0B0D" opacity=".2" />
              <circle cx="49" cy="70" r="8.5" fill="#09090B" />
              <circle cx="71" cy="70" r="8.5" fill="#09090B" />
              <circle cx="51.5" cy="67" r="2.4" fill="#fff" />
              <circle cx="73.5" cy="67" r="2.4" fill="#fff" />
              <path d="M50 98 Q60 106 70 98" stroke="#09090B" strokeWidth="3" fill="none" strokeLinecap="round" opacity=".65" />
              <path d="M42 112 L36 130 M78 112 L84 130" stroke={style.accent} strokeWidth="4" strokeLinecap="round" opacity=".8" />
            </svg>
          </div>
          <p className="mt-3 max-w-[210px] text-[8.5px] leading-relaxed text-white/50">
            {shot?.camera || 'Aşırı yakın makro, göz hizası'}
          </p>
        </div>

        <div className="absolute inset-x-0 bottom-[27%] z-20 px-4">
          <div className="mx-auto w-fit max-w-full rounded-md bg-black/45 px-2 py-1 backdrop-blur-sm">
            <p
              className="text-center text-[13px] font-extrabold leading-tight text-white"
              style={{ textShadow: '0 1px 2px rgba(0,0,0,.95), 0 0 8px rgba(0,0,0,.65)' }}
            >
              {words.map((word, index) => (
                <span key={index} className={index === words.length - 1 ? 'text-[#A3E635]' : ''}>
                  {word}{' '}
                </span>
              ))}
            </p>
          </div>
          <p className="mt-1 text-center text-[7.5px] font-semibold uppercase tracking-[0.15em] text-white/40">
            {script?.subtitle_style_json?.font || 'Plus Jakarta Sans ExtraBold'} · karaoke
          </p>
        </div>

        {safeZone && (
          <>
            <div className="absolute bottom-[24%] right-2.5 z-20 flex flex-col items-center gap-3.5">
              {[
                { icon: Heart, label: '12,4B' },
                { icon: MessageCircle, label: '1.284' },
                { icon: Bookmark, label: '870' },
                { icon: Share2, label: '2.140' },
              ].map(({ icon: Icon, label }) => (
                <div key={label} className="flex flex-col items-center gap-0.5">
                  <Icon size={18} className="text-white drop-shadow" strokeWidth={2.2} />
                  <span className="mono text-[6.5px] font-semibold text-white/80">{label}</span>
                </div>
              ))}
              <div className="mt-1 flex h-7 w-7 items-center justify-center rounded-full border border-white/40 bg-black/60">
                <Music2 size={13} className="animate-spin text-white" style={{ animationDuration: '6s' }} />
              </div>
            </div>

            <div className="absolute bottom-[6%] left-3 right-12 z-20">
              <p className="text-[8.5px] font-bold text-white">@roachlab.tr</p>
              <p className="mt-1 line-clamp-2 text-[7.5px] leading-relaxed text-white/80">
                {script?.caption_variants_json?.[0]?.text || 'Gece yarısı tezgah altı medeniyeti · #roachlab #böcekkomedi'}
              </p>
              <div className="mt-1.5 flex items-center gap-1 text-[7px] text-white/60">
                <Music2 size={8} /> orijinal ses — RoachLab
              </div>
            </div>

            <div className="pointer-events-none absolute inset-x-2.5 top-[14%] z-30 rounded-lg border border-dashed border-acid/40">
              <span className="absolute -top-2 left-2 rounded bg-[#0B0B0D] px-1 text-[6.5px] font-bold tracking-widest text-acid">SAFE ZONE</span>
            </div>
            <div className="pointer-events-none absolute inset-x-0 bottom-[20.5%] z-30 border-t border-dashed border-amber/60">
              <span className="absolute -top-2 right-2 rounded bg-[#0B0B0D] px-1 text-[6.5px] font-bold tracking-widest text-amber">ALTYAZI LİMİTİ</span>
            </div>
          </>
        )}

        <div className="absolute bottom-[2%] left-3 right-3 z-20 h-0.5 overflow-hidden rounded-full bg-white/15">
          <div className="h-full rounded-full bg-white transition-all" style={{ width: `${percent}%` }} />
        </div>
      </div>

      <div className="mt-2.5 flex items-center justify-between gap-2 px-0.5">
        <div className="flex items-center gap-1.5">
          {isLong ? <ShieldAlert size={12} className="text-amber" /> : <ShieldCheck size={12} className="text-acid" />}
          <span className={cn('text-[9.5px] font-medium', isLong ? 'text-amber' : 'text-zinc-400')}>
            {isLong ? 'Altyazı uzun — 2 satıra sığdırın' : 'Altyazı güvenli alanda'}
          </span>
        </div>
        <Badge tone="zinc">9:16 · {script?.target_duration_sec || 14}s</Badge>
      </div>
    </div>
  )
}
