import { useEffect, useState } from 'react'
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react'
import { subscribeToast, dismissToast } from '../lib/toast'

const icons = {
  success: CheckCircle2,
  error: AlertTriangle,
  info: Info,
}
const colors = {
  success: 'border-acid/30 bg-[#141b0b] text-acid',
  error: 'border-crimson/30 bg-[#1d0d0d] text-crimson',
  info: 'border-white/15 bg-[#141417] text-zinc-200',
}

export default function Toaster() {
  const [items, setItems] = useState([])
  useEffect(() => {
    return subscribeToast((event) => {
      if (event.dismiss) {
        setItems((prev) => prev.filter((i) => i.id !== event.id))
      } else {
        setItems((prev) => [...prev.slice(-3), event])
      }
    })
  }, [])
  return (
    <div className="pointer-events-none fixed bottom-24 right-4 z-[90] flex w-[min(92vw,380px)] flex-col gap-2 lg:bottom-6">
      {items.map((item) => {
        const Icon = icons[item.type] || Info
        return (
          <div
            key={item.id}
            className={`pointer-events-auto flex animate-fade-up items-start gap-2.5 rounded-xl border px-3.5 py-3 text-sm shadow-2xl backdrop-blur ${colors[item.type] || colors.info}`}
          >
            <Icon size={17} className="mt-0.5 shrink-0" />
            <p className="flex-1 leading-snug">{item.message}</p>
            <button onClick={() => dismissToast(item.id)} className="text-current/60 hover:text-current">
              <X size={15} />
            </button>
          </div>
        )
      })}
    </div>
  )
}
