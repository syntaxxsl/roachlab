import { useEffect, useState } from 'react'

export default function Mediakit() {
  const [data, setData] = useState(null)
  useEffect(() => {
    fetch('/api/public/mediakit').then((r) => r.json()).then(setData).catch(() => setData(null))
  }, [])
  return (
    <div className="min-h-screen bg-[#09090B] px-6 py-10 text-zinc-100">
      <div className="mx-auto max-w-3xl">
        <h1 className="font-display text-3xl font-extrabold text-acid">RoachLab Media Kit</h1>
        <p className="mt-2 text-sm text-zinc-400">{data?.tagline}</p>
        <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            ['Videolar', data?.stats?.total_videos],
            ['Toplam izlenme', data?.stats?.total_views],
            ['Ort. tamamlanma', `${data?.stats?.avg_completion_rate ?? 0}%`],
            ['Kanallar', data?.stats?.channels],
          ].map(([label, val]) => (
            <div key={label} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
              <p className="text-[10px] uppercase tracking-wider text-zinc-500">{label}</p>
              <p className="mono mt-1 text-2xl font-bold text-acid">{val ?? '—'}</p>
            </div>
          ))}
        </div>
        <div className="mt-8">
          <h2 className="text-lg font-bold">Kanallar</h2>
          <ul className="mt-3 space-y-2">
            {(data?.channels || []).map((c) => (
              <li key={c.handle} className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.02] px-3 py-2 text-sm">
                <span>{c.name}</span>
                <span className="text-zinc-500">{c.handle} · {c.platform}</span>
              </li>
            ))}
          </ul>
        </div>
        <p className="mt-8 text-xs text-zinc-500">İletişim: {data?.contact}</p>
      </div>
    </div>
  )
}
PY