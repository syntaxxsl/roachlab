const STORAGE_KEY = 'roachlab.token'
const LEGACY_KEY = 'roachlab_token'

let memoryToken = null

export function getToken() {
  if (memoryToken) return memoryToken
  try {
    const stored = localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_KEY)
    if (stored) memoryToken = stored
    return stored
  } catch {
    return null
  }
}

export function setToken(token) {
  memoryToken = token || null
  try {
    if (token) localStorage.setItem(STORAGE_KEY, token)
    else localStorage.removeItem(STORAGE_KEY)
    localStorage.removeItem(LEGACY_KEY)
  } catch {
    /* gizli mod: bellek içi token yeterli */
  }
}

export function clearToken() {
  setToken(null)
}

export function notifyUnauthorized() {
  if (typeof window !== 'undefined') window.dispatchEvent(new Event('roachlab:unauthorized'))
}
