const intFormatter = new Intl.NumberFormat('tr-TR')

export function fmtInt(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return intFormatter.format(Math.round(Number(value)))
}

export function fmtCompact(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '—'
  if (Math.abs(n) >= 1_000_000_000) return `${(n / 1_000_000_000).toFixed(1).replace('.', ',')} Mr`
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toFixed(1).replace('.', ',')}M`
  if (Math.abs(n) >= 1_000) return `${(n / 1_000).toFixed(1).replace('.', ',')}B`
  return intFormatter.format(Math.round(n))
}

export function fmtMoney(value, digits = 2) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '—'
  return `$${n.toFixed(digits)}`
}

export function fmtPct(value, digits = 1) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '—'
  return `${n.toFixed(digits).replace('.', ',')}%`
}

export function fmtSec(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '—'
  return `${n.toFixed(n % 1 === 0 ? 0 : 1).replace('.', ',')} sn`
}

export function fmtDate(value, opts = {}) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleDateString('tr-TR', { day: '2-digit', month: 'short', ...opts })
}

export function fmtTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })
}

export function fmtDateTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return `${d.toLocaleDateString('tr-TR', { day: '2-digit', month: 'short' })} · ${fmtTime(d)}`
}

export function timeAgo(value) {
  if (!value) return '—'
  const d = new Date(value)
  const diff = (Date.now() - d.getTime()) / 1000
  if (diff < 60) return 'şimdi'
  if (diff < 3600) return `${Math.floor(diff / 60)} dk önce`
  if (diff < 86400) return `${Math.floor(diff / 3600)} sa önce`
  if (diff < 604800) return `${Math.floor(diff / 86400)} gün önce`
  return fmtDate(value)
}

export function countdown(target) {
  if (!target) return null
  const diff = Math.max(0, Math.floor((new Date(target).getTime() - Date.now()) / 1000))
  const days = Math.floor(diff / 86400)
  const hours = Math.floor((diff % 86400) / 3600)
  const minutes = Math.floor((diff % 3600) / 60)
  const seconds = diff % 60
  return { days, hours, minutes, seconds, total: diff, text: `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}` }
}

export const STATUS = {
  idea: { label: 'Fikir', tone: 'zinc' },
  draft: { label: 'Senaryo', tone: 'amber' },
  critic_approved: { label: 'Eleştirmen Onayı', tone: 'sky' },
  ready: { label: 'Hazır', tone: 'lime' },
  archived: { label: 'Arşiv', tone: 'zinc' },
  queued: { label: 'Kuyrukta', tone: 'sky' },
  rendering: { label: 'Render', tone: 'amber' },
  uploading: { label: 'Yükleniyor', tone: 'amber' },
  awaiting_approval: { label: 'Onay Bekliyor', tone: 'amber' },
  published: { label: 'Yayında', tone: 'lime' },
  failed: { label: 'Başarısız', tone: 'red' },
  dead_letter: { label: 'Dead-Letter', tone: 'red' },
  cancelled: { label: 'İptal', tone: 'zinc' },
  active: { label: 'Aktif', tone: 'lime' },
  paused: { label: 'Duraklatıldı', tone: 'amber' },
  warming: { label: 'Isınıyor', tone: 'sky' },
  clean: { label: 'Temiz', tone: 'lime' },
  censored: { label: 'Sansürlendi', tone: 'amber' },
  flagged: { label: 'İşaretli', tone: 'red' },
}

export function platformLabel(value) {
  return (
    {
      tiktok: 'TikTok',
      instagram_reels: 'Instagram Reels',
      youtube_shorts: 'YouTube Shorts',
      tiktok_api: 'TikTok API',
      simulated: 'Simülasyon',
    }[value] || value || '—'
  )
}

export function tagLabel(value) {
  return (
    {
      funny_quote: 'Komik alıntı',
      debate: 'Tartışma',
      series_request: 'Seri isteği',
      poll_vote: 'Anket oyu',
      critique: 'Eleştiri',
    }[value] || value
  )
}

export function expressionLabel(value) {
  return value
}

export function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0])
    .join('')
    .toUpperCase()
}
