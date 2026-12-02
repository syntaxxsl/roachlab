import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { useChannels } from '../lib/api'

const ChannelContext = createContext(null)

export function ChannelProvider({ children }) {
  const { data: channels = [], isLoading, isError, error } = useChannels()
  const [selectedId, setSelectedId] = useState(() => {
    const stored = Number(localStorage.getItem('roachlab.channel'))
    return Number.isFinite(stored) && stored > 0 ? stored : null
  })

  useEffect(() => {
    if (!channels.length) return
    if (!selectedId || !channels.some((c) => c.id === selectedId)) setSelectedId(channels[0].id)
  }, [channels, selectedId])

  useEffect(() => {
    if (selectedId) localStorage.setItem('roachlab.channel', String(selectedId))
  }, [selectedId])

  const value = useMemo(() => {
    const channel = channels.find((c) => c.id === selectedId) || channels[0] || null
    return {
      channels,
      isLoading,
      isError,
      error,
      channel,
      channelId: channel?.id ?? null,
      setChannelId: setSelectedId,
    }
  }, [channels, selectedId, isLoading, isError, error])

  return <ChannelContext.Provider value={value}>{children}</ChannelContext.Provider>
}

export function useChannel() {
  const ctx = useContext(ChannelContext)
  if (!ctx) throw new Error('useChannel, ChannelProvider içinde kullanılmalı')
  return ctx
}
