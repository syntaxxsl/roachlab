import {
  LayoutDashboard, Radar, Orbit, Clapperboard, Film, Columns3, LineChart, Settings, Wand2, Trophy,
} from 'lucide-react'

export const NAV_SECTIONS = [
  {
    label: 'STÜDYO',
    items: [
      { to: '/', label: 'Komuta Merkezi', icon: LayoutDashboard, description: 'KPI, sıradaki yayın, hızlı aksiyonlar' },
      { to: '/radar', label: 'Radar & Trend', icon: Radar, description: 'Trend hijack ve kalıp dönüşümü' },
      { to: '/universe', label: 'Evren & Kalıp', icon: Orbit, description: 'Karakter, mekan, seri, lore' },
      { to: '/studio', label: 'Pro Stüdyo', icon: Clapperboard, description: 'Storyboard, eleştirmen, safe-zone' },
      { to: '/production', label: 'Üretim Modülleri', icon: Wand2, description: 'Asset vault, mastering, SFX, swipe test' },
      { to: '/growth', label: 'Büyüme & Gelir', icon: Trophy, description: 'Story arc, news, seasonal, merch, digest' },
    ],
  },
  {
    label: 'OPERASYON',
    items: [
      { to: '/media', label: 'Medya & Derleme', icon: Film, description: 'Render, yedek havuz, 60s derleme' },
      { to: '/schedule', label: 'Üretim Hattı', icon: Columns3, description: 'Kanban, takvim, retry' },
      { to: '/analytics', label: 'Algoritma & ROI', icon: LineChart, description: 'Heatmap, tutunma, yorum madenciliği' },
    ],
  },
  {
    label: 'SİSTEM',
    items: [{ to: '/settings', label: 'Sistem Ayarları', icon: Settings, description: 'Kanallar, API anahtarları, audit log' }],
  },
]

export const NAV_ITEMS = NAV_SECTIONS.flatMap((section) => section.items)

export const PAGE_TITLES = {
  '/': { title: 'Komuta Merkezi', subtitle: 'Kanal sağlığı, yayın nabzı ve öğrenme döngüsü' },
  '/radar': { title: 'Radar & Trend Hijack', subtitle: 'Yükselen trendleri böcek dünyasına çevir' },
  '/universe': { title: 'Evren & Kalıp Kasası', subtitle: 'Mizah mekanikleri, karakterler, mekanlar ve hafıza' },
  '/studio': { title: 'Pro Senaryo & Storyboard', subtitle: 'Kare kare kurgu, eleştirmen onayı ve 9:16 önizleme' },
  '/production': { title: 'Üretim & Stüdyo Modülleri', subtitle: 'Asset vault, FFmpeg mastering, SFX, swipe test' },
  '/growth': { title: 'Büyüme & Topluluk & Gelir', subtitle: 'Story arc, news hijack, seasonal, merch, digest' },
  '/media': { title: 'Medya & Derleme Stüdyosu', subtitle: 'Render kuyruğu, yedek havuz ve Creator Rewards derlemeleri' },
  '/schedule': { title: 'Üretim Hattı & Takvim', subtitle: 'Kanban, yayın slotları ve dayanıklı retry yönetimi' },
  '/analytics': { title: 'Algoritma & Öğrenme Motoru', subtitle: 'Tutunma, momentum, yorum madenciliği ve ROI' },
  '/settings': { title: 'Sistem Ayarları', subtitle: 'Çoklu kanal, API köprüleri, güvenlik ve veritabanı' },
}
