import { useEffect, useState } from 'react'
import { Play, RefreshCw, Download, Film, CheckCircle2, AlertTriangle, Clock } from 'lucide-react'
import { useApi } from '../lib/api'
import { Badge, Button, cn, EmptyState, Panel } from './ui'

export default function VideoPreview({ videoId, className }) {
  const [video, setVideo] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const { data, isLoading: apiLoading, refetch } = useApi(
    videoId ? `/api/videos/${videoId}` : null,
    { enabled: !!videoId }
  )

  useEffect(() => {
    if (apiLoading) {
      setIsLoading(true)
      return
    }
    setIsLoading(false)
    if (data) {
      setVideo(data)
      setError(null)
    } else if (!apiLoading && videoId) {
      setError('Video bulunamadı')
    }
  }, [data, apiLoading, videoId])

  const videoUrl = video?.file_or_preview_url ? `${video.file_or_preview_url}` : null
  const isReady = video?.production_status === 'ready'
  const isFailed = video?.production_status === 'failed'
  const isRendering = video?.production_status === 'rendering' || video?.production_status === 'queued'

  if (isLoading) {
    return (
      <Panel className={cn('p-6', className)}>
        <div className="flex flex-col items-center justify-center gap-3 text-center">
          <div className="flex h-12 w-12 rounded-full border border-acid/30 border-t-acid animate-spin" />
          <p className="text-xs text-zinc-500">Video hazırlanıyor…</p>
        </div>
      </Panel>
    )
  }

  if (error || !video) {
    return (
      <Panel className={cn('p-6', className)}>
        <EmptyState
          icon={Film}
          title={error || 'Video yok'}
          description="Henüz render edilmiş bir video bulunamadı. Üretim sayfasından bir video oluşturabilirsiniz."
        />
      </Panel>
    )
  }

  return (
    <Panel className={cn('p-0', className)}>
      <div className="p-4 border-b border-white/[0.07]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="label-xs mb-1">VIDEO ÖNİZLEME</p>
            <h3 className="font-display text-lg font-bold text-zinc-50">{video.title || 'Başlıksız Video'}</h3>
            <p className="mt-0.5 text-xs text-zinc-500">
              #{video.id} · {video.channel_name || '—'} · {video.script_title || '—'}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge
              tone={
                isReady
                  ? 'lime'
                  : isFailed
                    ? 'red'
                    : isRendering
                      ? 'amber'
                      : 'zinc'
              }
            >
              {isReady ? 'Hazır' : isFailed ? 'Hata' : isRendering ? 'Render ediliyor…' : 'Bekliyor'}
            </Badge>
            {isReady && video.duration_sec && (
              <Badge tone="zinc">{Math.round(video.duration_sec)}s</Badge>
            )}
          </div>
        </div>
      </div>

      <div className="p-4">
        {isReady && videoUrl ? (
          <div className="relative mx-auto aspect-[9/16] w-full max-w-[340px] overflow-hidden rounded-[20px] border-[2px] border-zinc-800 bg-black shadow-[0_20px_60px_-20px_rgba(0,0,0,.8)]">
            <video
              autoPlay
              muted
              playsInline
              loop
              className="w-full h-full object-cover"
              poster={video.thumbnail_url || videoUrl}
            >
              <source src={videoUrl} type="video/mp4" />
              Tarayıcınız video oynatmayı desteklemiyor.
            </video>
            <div className="absolute inset-0 flex items-center justify-center bg-black/20">
              <button
                onClick={(e) => {
                  e.preventDefault()
                  const v = e.currentTarget.closest('div').querySelector('video')
                  v?.play()
                }}
                className="flex h-12 w-12 items-center justify-center rounded-full bg-black/60 backdrop-blur hover:bg-black/80 transition"
              >
                <Play size={24} className="text-white ml-1" />
              </button>
            </div>
            <div className="absolute bottom-2 left-2 right-2 flex justify-between px-2">
              <span className="text-[11px] font-mono text-white drop-shadow">@roachlab.tr</span>
              <span className="text-[11px] font-mono text-white drop-shadow">
                {Math.floor((video.duration_sec || 0) / 60)}:{String(Math.floor((video.duration_sec || 0) % 60)).padStart(2, '0')}
              </span>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center gap-3 py-12 text-center">
            {isFailed ? (
              <>
                <AlertTriangle size={32} className="text-crimson" />
                <p className="text-sm text-zinc-400">Render başarısız oldu.</p>
                <Button
                  variant="outline"
                  icon={RefreshCw}
                  onClick={() => refetch()}
                  disabled={isRendering}
                >
                  Tekrar Dene
                </Button>
              </>
            ) : isRendering ? (
              <>
                <Clock size={32} className="text-amber animate-spin" />
                <p className="text-sm text-zinc-400">
                  Video render ediliyor… %{video.render_progress_pct || 0}
                </p>
                <div className="w-full h-1.5 bg-white/[0.07] rounded-full overflow-hidden">
                  <div
                    className="h-full bg-acid transition-all duration-300"
                    style={{ width: `${Math.min(100, video.render_progress_pct || 0)}%` }}
                  />
                </div>
              </>
            ) : (
              <>
                <Film size={32} className="text-zinc-600" />
                <p className="text-sm text-zinc-500">Henüz video dosyası yok.</p>
              </>
            )}
          </div>
        )}
      </div>

      {isReady && videoUrl && (
        <div className="p-4 border-t border-white/[0.07] flex items-center justify-between gap-3">
          <Button
            variant="outline"
            icon={Download}
            size="sm"
            onClick={() => {
              const a = document.createElement('a')
              a.href = videoUrl
              a.download = `${video.title || 'video'}.mp4`
              document.body.appendChild(a)
              a.click()
              document.body.removeChild(a)
            }}
          >
            İndir
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => navigator.clipboard.writeText(window.location.origin + videoUrl)}
          >
            Linki Kopyala
          </Button>
          <span className="text-xs text-zinc-500">
            Dosya: {video.file_or_preview_url}
          </span>
        </div>
      )}
    </Panel>
  )
}
