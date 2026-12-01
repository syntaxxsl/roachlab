import { useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from './toast'
import { clearToken, getToken, notifyUnauthorized } from './token'

const BASE = '/api'

function authHeaders(extra = {}) {
  const headers = { ...extra }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

async function readError(res) {
  let detail = `HTTP ${res.status}`
  try {
    const data = await res.json()
    detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data)
  } catch {
    /* gövde yok */
  }
  return detail
}

export async function api(path, { method = 'GET', body, signal } = {}) {
  const url = path.startsWith('/api') ? path : `${BASE}${path}`
  const headers = authHeaders(body !== undefined ? { 'Content-Type': 'application/json' } : {})
  const res = await fetch(url, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  })
  if (res.status === 401) {
    // Token süresi dolmuş veya geçersiz → kilit ekranına dön.
    if (!path.includes('/auth/login')) {
      clearToken()
      notifyUnauthorized()
    }
    throw new Error(await readError(res))
  }
  if (!res.ok) {
    throw new Error(await readError(res))
  }
  if (res.status === 204) return null
  const type = res.headers.get('content-type') || ''
  return type.includes('application/json') ? res.json() : res.text()
}

export async function downloadFile(path, fallbackName = 'roachlab-yedek.db') {
  const url = path.startsWith('/api') ? path : `${BASE}${path}`
  const res = await fetch(url, { headers: authHeaders() })
  if (res.status === 401) {
    clearToken()
    notifyUnauthorized()
    throw new Error('Oturum süresi doldu. Lütfen tekrar giriş yapın.')
  }
  if (!res.ok) throw new Error(await readError(res))
  const blob = await res.blob()
  const disposition = res.headers.get('content-disposition') || ''
  const match = disposition.match(/filename="?([^";]+)"?/i)
  const filename = match ? match[1].trim() : fallbackName
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1500)
  return { filename, bytes: blob.size }
}

export function useApi(path, options = {}) {
  const { enabled, refetchInterval, ...rest } = options
  return useQuery({
    queryKey: ['api', path],
    queryFn: () => api(path),
    enabled: enabled === undefined ? Boolean(path) : enabled,
    staleTime: 6000,
    refetchInterval,
    ...rest,
  })
}

export function useApiMutation(defaultMethod = 'POST') {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ path, body, method, successMessage }) =>
      api(path, { method: method || defaultMethod, body }).then((data) => ({ data, successMessage })),
    onSuccess: ({ successMessage }) => {
      qc.invalidateQueries()
      if (successMessage) toast(successMessage, 'success')
    },
    onError: (error) => toast(error.message || 'İşlem başarısız oldu', 'error'),
  })
}

export function useLiveEvents(onEvent) {
  const callback = useRef(onEvent)
  callback.current = onEvent
  useEffect(() => {
    let source
    let retry
    let stopped = false
    const connect = () => {
      const token = getToken()
      source = new EventSource(`/api/events${token ? `?token=${encodeURIComponent(token)}` : ''}`)
      const names = [
        'render.start', 'render.progress', 'render.complete', 'render.failed',
        'compilation.start', 'compilation.complete', 'generation.start', 'generation.script',
        'critic.scored', 'critic.revised', 'compliance.scanned', 'script.created', 'script.updated',
        'script.hooks', 'script.hook_applied', 'script.produced', 'publish.uploading', 'publish.success',
        'publish.retry', 'publish.dead_letter', 'publish.throttled', 'metrics.synced', 'batch.start',
        'batch.progress', 'batch.complete', 'radar.scanned', 'radar.adapted', 'radar.converted',
        'seed.completed', 'telegram.sent', 'schedule.created', 'schedule.updated', 'schedule.cancelled',
        'schedule.backup', 'video.render_queued', 'video.updated', 'comment.created', 'winner.created',
        'settings.updated', 'lore.created', 'pattern.updated', 'channel.created', 'channel.updated',
        'guard.kill_switch', 'guard.budget',
        'channel.deleted', 'scheduler.error', 'metrics.error', 'server.ready',
      ]
      names.forEach((name) => {
        source.addEventListener(name, (event) => {
          let parsed = {}
          try {
            parsed = JSON.parse(event.data)
          } catch {
            parsed = { event: name, payload: {} }
          }
          callback.current?.({ ...parsed, name })
        })
      })
      source.onerror = () => {
        source.close()
        if (!stopped) retry = setTimeout(connect, 4000)
      }
    }
    connect()
    return () => {
      stopped = true
      clearTimeout(retry)
      source?.close()
    }
  }, [])
}

export function useChannels() {
  return useApi('/api/channels')
}
