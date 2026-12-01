import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { X, Loader2, Inbox } from 'lucide-react'
import { STATUS } from '../lib/format'

export function cn(...parts) {
  return parts.filter(Boolean).join(' ')
}

export function Button({ children, variant = 'primary', size = 'md', icon: Icon, loading, className, ...props }) {
  const variants = {
    primary: 'bg-acid text-obsidian hover:bg-[#b4f04a] border border-acid/60 shadow-[0_8px_30px_-12px_rgba(163,230,53,.55)]',
    secondary: 'bg-white/[0.05] text-zinc-100 hover:bg-white/[0.09] border border-white/10',
    ghost: 'bg-transparent text-zinc-300 hover:bg-white/[0.06] border border-transparent',
    danger: 'bg-crimson/15 text-[#FCA5A5] hover:bg-crimson/25 border border-crimson/30',
    amber: 'bg-amber/15 text-amber hover:bg-amber/25 border border-amber/30',
    outline: 'bg-transparent text-acid hover:bg-acid/10 border border-acid/35',
  }
  const sizes = {
    xs: 'h-7 px-2.5 text-[11px] gap-1.5 rounded-lg',
    sm: 'h-8 px-3 text-xs gap-1.5 rounded-lg',
    md: 'h-10 px-4 text-sm gap-2 rounded-xl',
    lg: 'h-12 px-5 text-sm gap-2 rounded-xl',
    icon: 'h-9 w-9 rounded-xl justify-center',
  }
  return (
    <button
      className={cn(
        'focus-ring inline-flex select-none items-center justify-center font-semibold transition disabled:cursor-not-allowed disabled:opacity-40 max-lg:min-h-[44px]',
        variants[variant],
        sizes[size],
        className,
      )}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading ? <Loader2 size={15} className="animate-spin" /> : Icon ? <Icon size={15} /> : null}
      {children}
    </button>
  )
}

const tones = {
  lime: 'border-acid/25 bg-acid/10 text-acid',
  amber: 'border-amber/25 bg-amber/10 text-amber',
  red: 'border-crimson/25 bg-crimson/10 text-[#FCA5A5]',
  sky: 'border-sky-400/25 bg-sky-400/10 text-sky-300',
  violet: 'border-violet-400/25 bg-violet-400/10 text-violet-300',
  zinc: 'border-white/10 bg-white/[0.05] text-zinc-400',
  white: 'border-white/15 bg-white/[0.07] text-zinc-100',
}

export function Badge({ children, tone = 'zinc', dot = false, className }) {
  return (
    <span className={cn('inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[10px] font-semibold tracking-wide', tones[tone] || tones.zinc, className)}>
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" />}
      {children}
    </span>
  )
}

export function StatusBadge({ status }) {
  const item = STATUS[status] || { label: status || '—', tone: 'zinc' }
  return <Badge tone={item.tone} dot>{item.label}</Badge>
}

export function Panel({ children, className, ...props }) {
  return (
    <div className={cn('panel', className)} {...props}>
      {children}
    </div>
  )
}

export function SectionHeader({ title, subtitle, actions, className, icon: Icon }) {
  return (
    <div className={cn('flex flex-wrap items-end justify-between gap-3', className)}>
      <div>
        <div className="flex items-center gap-2">
          {Icon && <Icon size={16} className="text-acid" />}
          <h2 className="font-display text-[15px] font-bold tracking-tight text-zinc-100">{title}</h2>
        </div>
        {subtitle && <p className="mt-1 text-xs text-zinc-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

export function Stat({ label, value, hint, icon: Icon, tone = 'lime', className, mono = true }) {
  const toneText = { lime: 'text-acid', amber: 'text-amber', red: 'text-[#FCA5A5]', sky: 'text-sky-300', zinc: 'text-zinc-100' }[tone]
  return (
    <div className={cn('panel relative overflow-hidden p-4', className)}>
      <div className="flex items-start justify-between gap-2">
        <p className="label-xs">{label}</p>
        {Icon && <Icon size={15} className={cn('opacity-70', toneText)} />}
      </div>
      <p className={cn('mt-2.5 text-[26px] font-bold leading-none tracking-tight', mono && 'mono', toneText)}>{value}</p>
      {hint && <p className="mt-2 text-[11px] leading-snug text-zinc-500">{hint}</p>}
    </div>
  )
}

export function Progress({ value = 0, tone = 'lime', className, height = 'h-1.5', striped = false }) {
  const colors = { lime: 'bg-acid', amber: 'bg-amber', red: 'bg-crimson', sky: 'bg-sky-400', zinc: 'bg-zinc-500' }
  return (
    <div className={cn('w-full overflow-hidden rounded-full bg-white/[0.07]', height, className)}>
      <div
        className={cn('h-full rounded-full transition-all duration-500', colors[tone], striped && 'animate-pulsebar')}
        style={{ width: `${Math.max(0, Math.min(100, Number(value) || 0))}%` }}
      />
    </div>
  )
}

export function Skeleton({ className }) {
  return <div className={cn('skeleton', className)} />
}

export function PageSkeleton() {
  return (
    <div className="space-y-4">
      <div className="flex gap-3">
        <Skeleton className="h-24 flex-1" />
        <Skeleton className="h-24 flex-1" />
        <Skeleton className="h-24 flex-1" />
        <Skeleton className="h-24 flex-1" />
      </div>
      <Skeleton className="h-64 w-full" />
      <div className="grid gap-4 lg:grid-cols-3">
        <Skeleton className="h-48" />
        <Skeleton className="h-48" />
        <Skeleton className="h-48" />
      </div>
    </div>
  )
}

export function Field({ label, hint, children, className }) {
  return (
    <label className={cn('block', className)}>
      {label && <span className="label-xs mb-1.5 block">{label}</span>}
      {children}
      {hint && <span className="mt-1 block text-[10px] leading-snug text-zinc-600">{hint}</span>}
    </label>
  )
}

export function Modal({ open, onClose, title, subtitle, children, footer, width = 'max-w-lg' }) {
  useEffect(() => {
    if (!open) return
    const handler = (e) => {
      if (e.key === 'Escape') onClose?.()
    }
    document.addEventListener('keydown', handler)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', handler)
      document.body.style.overflow = ''
    }
  }, [open, onClose])
  if (!open) return null
  return createPortal(
    <div className="fixed inset-0 z-[95] flex items-end justify-center bg-black/70 p-0 backdrop-blur-sm sm:items-center sm:p-6" onMouseDown={onClose}>
      <div
        className={cn('panel max-h-[92vh] w-full overflow-y-auto rounded-b-none rounded-t-2xl p-5 sm:rounded-2xl', width)}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-start justify-between gap-4">
          <div>
            <h3 className="font-display text-lg font-bold text-zinc-50">{title}</h3>
            {subtitle && <p className="mt-1 text-xs leading-relaxed text-zinc-500">{subtitle}</p>}
          </div>
          <button onClick={onClose} className="rounded-lg p-1.5 text-zinc-500 hover:bg-white/5 hover:text-zinc-200">
            <X size={18} />
          </button>
        </div>
        {children}
        {footer && <div className="mt-5 flex justify-end gap-2 border-t border-white/[0.08] pt-4">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}

export function Toggle({ checked, onChange, label, description, disabled }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div>
        {label && <p className="text-sm font-medium text-zinc-200">{label}</p>}
        {description && <p className="mt-0.5 text-[11px] text-zinc-500">{description}</p>}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => onChange?.(!checked)}
        className={cn(
          'relative h-6 w-11 shrink-0 rounded-full border transition',
          checked ? 'border-acid/50 bg-acid/30' : 'border-white/10 bg-white/[0.07]',
          disabled && 'opacity-40',
        )}
      >
        <span
          className={cn(
            'absolute top-0.5 h-4.5 w-4.5 rounded-full transition-all',
            checked ? 'left-[22px] bg-acid' : 'left-0.5 bg-zinc-400',
          )}
          style={{ height: 18, width: 18 }}
        />
      </button>
    </div>
  )
}

export function Tabs({ tabs, value, onChange, className }) {
  return (
    <div className={cn('flex gap-1 overflow-x-auto rounded-xl border border-white/10 bg-white/[0.03] p-1 scrollbar-none', className)}>
      {tabs.map((tab) => {
        const active = value === tab.value
        return (
          <button
            key={tab.value}
            onClick={() => onChange(tab.value)}
            className={cn(
              'flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition max-lg:min-h-[44px]',
              active ? 'bg-acid/15 text-acid shadow-[inset_0_0_0_1px_rgba(163,230,53,.25)]' : 'text-zinc-500 hover:text-zinc-200',
            )}
          >
            {tab.icon && <tab.icon size={13} />}
            {tab.label}
            {tab.count !== undefined && (
              <span className={cn('mono rounded-full px-1.5 text-[10px]', active ? 'bg-acid/20' : 'bg-white/[0.05]')}>{tab.count}</span>
            )}
          </button>
        )
      })}
    </div>
  )
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-white/10 bg-white/[0.015] px-6 py-14 text-center">
      <div className="mb-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-zinc-500">
        <Icon size={22} />
      </div>
      <p className="font-display text-sm font-semibold text-zinc-200">{title}</p>
      {description && <p className="mt-1.5 max-w-sm text-xs leading-relaxed text-zinc-500">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ScoreRing({ score = 0, size = 64, label = 'Puan' }) {
  const pct = Math.max(0, Math.min(1, score / 10))
  const radius = (size - 8) / 2
  const circumference = 2 * Math.PI * radius
  const color = score >= 8 ? '#A3E635' : score >= 6 ? '#F59E0B' : '#EF4444'
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="5" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - pct)}
          className="transition-all duration-700"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="mono text-sm font-bold" style={{ color }}>
          {Number(score || 0).toFixed(1)}
        </span>
        <span className="text-[8px] uppercase tracking-wider text-zinc-500">{label}</span>
      </div>
    </div>
  )
}

export function Sparkline({ data = [], height = 52, color = '#A3E635' }) {
  const values = data.map((d) => (typeof d === 'number' ? d : d.views || 0))
  if (values.length < 2) return <div className="h-[52px] rounded-lg bg-white/[0.02]" />
  const max = Math.max(...values, 1)
  const min = Math.min(...values, 0)
  const width = 220
  const points = values.map((value, i) => {
    const x = (i / (values.length - 1)) * width
    const y = height - 4 - ((value - min) / Math.max(1, max - min)) * (height - 10)
    return [x, y]
  })
  const path = points.map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const area = `${path} L${width},${height} L0,${height} Z`
  const id = `spark-${color.replace('#', '')}`
  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full" style={{ height }} preserveAspectRatio="none">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.28" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill={`url(#${id})`} />
      <path d={path} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}

export function StatLine({ label, value, mono = true, tone }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2">
      <span className="text-xs text-zinc-500">{label}</span>
      <span className={cn('text-xs font-semibold', mono && 'mono', tone || 'text-zinc-200')}>{value}</span>
    </div>
  )
}

export { Loader2 }
