import { useState } from 'react'
import { Eye, EyeOff, Fingerprint, KeyRound, Lock, Loader2, ShieldCheck } from 'lucide-react'
import { useAuth } from '../lib/auth'
import { Button, cn } from '../components/ui'

function RoachMark({ size = 56 }) {
  return (
    <svg viewBox="0 0 64 64" width={size} height={size} aria-hidden="true">
      <defs>
        <radialGradient id="login-roach-glow" cx="50%" cy="45%" r="55%">
          <stop offset="0%" stopColor="#A3E635" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#A3E635" stopOpacity="0" />
        </radialGradient>
      </defs>
      <circle cx="32" cy="32" r="31" fill="url(#login-roach-glow)" />
      <path d="M22 17 Q18 8 12 5 M42 17 Q46 8 52 5" stroke="#A3E635" strokeWidth="2.6" fill="none" strokeLinecap="round" />
      <ellipse cx="32" cy="38" rx="14" ry="16" fill="#A3E635" />
      <ellipse cx="32" cy="43" rx="9" ry="8" fill="#09090B" opacity="0.22" />
      <circle cx="26" cy="33" r="3.2" fill="#09090B" />
      <circle cx="38" cy="33" r="3.2" fill="#09090B" />
      <circle cx="27" cy="32" r="1" fill="#F4F4F5" />
      <circle cx="39" cy="32" r="1" fill="#F4F4F5" />
      <path d="M26 47 Q32 51 38 47" stroke="#09090B" strokeWidth="2" fill="none" strokeLinecap="round" />
    </svg>
  )
}

export default function Login() {
  const { signIn } = useAuth()
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    if (!password.trim() || loading) return
    setLoading(true)
    setError('')
    try {
      await signIn(password)
    } catch (err) {
      setError(err.message || 'Giriş başarısız oldu.')
      setPassword('')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-5 py-10">
      <div className="pointer-events-none absolute inset-0 hairline-grid opacity-40" />
      <div className="pointer-events-none absolute -top-40 left-1/2 h-[520px] w-[520px] -translate-x-1/2 rounded-full bg-acid/[0.09] blur-[120px]" />
      <div className="pointer-events-none absolute -bottom-52 right-[-120px] h-[420px] w-[420px] rounded-full bg-amber/[0.06] blur-[120px]" />

      <div className="relative w-full max-w-[420px]">
        <div className="mb-7 flex flex-col items-center text-center">
          <div className="relative flex h-[86px] w-[86px] items-center justify-center rounded-2xl border border-acid/25 bg-[#111114] shadow-glow">
            <RoachMark size={54} />
            <span className="absolute -bottom-2.5 flex h-6 w-6 items-center justify-center rounded-full border border-acid/40 bg-obsidian text-acid">
              <Lock size={11} />
            </span>
          </div>
          <h1 className="mt-6 font-display text-2xl font-extrabold tracking-tight text-zinc-50">
            RoachLab <span className="text-acid">v2</span>
          </h1>
          <p className="mono mt-1 text-[9px] font-semibold tracking-[0.32em] text-acid/80">NOCTURNAL LAB · PRO STUDIO</p>
          <p className="mt-3 max-w-[300px] text-[11.5px] leading-relaxed text-zinc-500">
            Laboratuvar gece de çalışır. Devam etmek için operatör parolasını girin.
          </p>
        </div>

        <form
          onSubmit={submit}
          className="panel relative overflow-hidden p-5 shadow-[0_30px_80px_-40px_rgba(0,0,0,0.95)] sm:p-6"
        >
          <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-acid/50 to-transparent" />

          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <KeyRound size={13} className="text-acid" />
              <p className="text-[12px] font-semibold text-zinc-200">Operatör Girişi</p>
            </div>
            <span className="mono flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.04] px-2 py-0.5 text-[8.5px] font-semibold tracking-[0.14em] text-zinc-400">
              <ShieldCheck size={9} className="text-acid" /> JWT · HS256
            </span>
          </div>

          <label className="label-xs mb-1.5 block" htmlFor="admin-password">
            Parola
          </label>
          <div className="relative">
            <input
              id="admin-password"
              type={visible ? 'text' : 'password'}
              value={password}
              onChange={(e) => {
                setPassword(e.target.value)
                if (error) setError('')
              }}
              placeholder="••••••••••"
              autoComplete="current-password"
              autoFocus
              disabled={loading}
              className={cn('input mono pr-11 text-[13px] tracking-[0.18em]', error && 'border-crimson/50 focus:border-crimson/60')}
            />
            <button
              type="button"
              onClick={() => setVisible((v) => !v)}
              className="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-zinc-500 transition hover:text-zinc-200"
              aria-label={visible ? 'Parolayı gizle' : 'Parolayı göster'}
            >
              {visible ? <EyeOff size={14} /> : <Eye size={14} />}
            </button>
          </div>

          {error && (
            <p className="mt-2.5 flex items-start gap-1.5 rounded-lg border border-crimson/25 bg-crimson/[0.08] px-2.5 py-2 text-[10.5px] leading-relaxed text-[#FCA5A5]">
              <Fingerprint size={12} className="mt-0.5 shrink-0" />
              {error}
            </p>
          )}

          <Button type="submit" size="lg" className="mt-4 w-full" disabled={!password.trim() || loading}>
            {loading ? <Loader2 size={15} className="animate-spin" /> : <Lock size={15} />}
            {loading ? 'Doğrulanıyor…' : 'Kilidi Aç'}
          </Button>

          <div className="mt-4 flex items-center justify-between border-t border-white/[0.06] pt-3">
            <span className="mono text-[8.5px] tracking-[0.12em] text-zinc-600">TEK KULLANICI · OTURUM 12 SAAT</span>
            <span className="mono flex items-center gap-1 text-[8.5px] tracking-[0.12em] text-acid/70">
              <span className="h-1 w-1 animate-pulse rounded-full bg-acid" /> SECURE
            </span>
          </div>
        </form>

        <p className="mt-5 text-center text-[9.5px] leading-relaxed text-zinc-600">
          Parola <span className="mono text-zinc-500">ADMIN_PASSWORD</span> ortam değişkeninden okunur.
          <br />
          Tüm API uçları ve canlı olay akışı token olmadan kapalıdır.
        </p>
      </div>
    </div>
  )
}
