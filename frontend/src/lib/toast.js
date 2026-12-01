let listeners = new Set()
let counter = 0

export function toast(message, type = 'success', timeout = 4000) {
  const item = { id: ++counter, message, type }
  listeners.forEach((fn) => fn(item))
  if (timeout) setTimeout(() => dismissToast(item.id), timeout)
  return item.id
}

export function dismissToast(id) {
  listeners.forEach((fn) => fn({ id, dismiss: true }))
}

export function subscribeToast(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}
