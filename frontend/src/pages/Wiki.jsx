import { useEffect, useState } from 'react'

export default function Wiki() {
  const [data, setData] = useState(null)
  useEffect(() => {
    fetch('/api/public/wiki').then((r) => r.json()).then(setData).catch(() => setData(null))
  }, [])
  return (
    <div className="min-h-screen bg-[#09090B] px-6 py-10 text-zinc-100">
      <div className="mx-auto max-w-4xl">
        <h1 className="font-display text-3xl font-extrabold text-acid">{data?.title || 'RoachLab Evreni'}</h1>
        <section className="mt-8">
          <h2 className="text-lg font-bold">Karakterler</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {(data?.characters || []).map((c) => (
              <div key={c.id} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <p className="font-semibold text-zinc-100">{c.name}</p>
                <p className="text-[11px] text-zinc-500">{c.archetype_role}</p>
                <p className="mt-2 text-xs text-zinc-400">{c.tone_style}</p>
                {c.catchphrase_style && <p className="mt-1 text-xs italic text-acid/80">“{c.catchphrase_style}”</p>}
              </div>
            ))}
          </div>
        </section>
        <section className="mt-8">
          <h2 className="text-lg font-bold">İlişkiler</h2>
          <ul className="mt-3 space-y-2">
            {(data?.relationships || []).map((r, i) => (
              <li key={i} className="rounded-lg border border-white/10 bg-white/[0.02] px-3 py-2 text-sm">
                <span className="font-semibold">{r.a}</span> ↔ <span className="font-semibold">{r.b}</span>
                <span className="ml-2 text-zinc-500">güven {r.trust_score} · düşmanlık {r.hostility_score}</span>
                {r.season_arc_suggestion && <p className="mt-1 text-xs text-acid/70">{r.season_arc_suggestion}</p>}
              </li>
            ))}
          </ul>
        </section>
        <section className="mt-8">
          <h2 className="text-lg font-bold">Lore</h2>
          <ul className="mt-3 space-y-2">
            {(data?.lore || []).map((e) => (
              <li key={e.id} className="rounded-lg border border-white/10 bg-white/[0.02] px-3 py-2 text-sm">
                <span className="text-zinc-500">{e.episode_ref}</span> {e.event_summary}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
PY