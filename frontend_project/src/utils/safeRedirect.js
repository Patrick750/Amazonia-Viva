export function obtenerRedirectSeguro(rawRedirect, fallback = '/') {
  const valor = Array.isArray(rawRedirect) ? rawRedirect[0] : rawRedirect
  if (typeof valor !== 'string') return fallback

  const trimmed = valor.trim()
  if (!trimmed) return fallback

  // Bloquear caracteres de control, backslashes y codificaciones evasivas de slash/backslash
  if (/[\x00-\x1f\x7f\\]/.test(trimmed) || /^\/(%2f|%5c)/i.test(trimmed)) {
    return fallback
  }

  // Solo rutas relativas que inicien con un único '/'
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) {
    return fallback
  }

  try {
    const parsed = new URL(trimmed, window.location.origin)
    if (parsed.origin !== window.location.origin) return fallback

    const destino = `${parsed.pathname}${parsed.search}${parsed.hash}`
    if (!destino.startsWith('/') || destino.startsWith('//')) return fallback
    if (destino.startsWith('/auth/')) return fallback

    return destino
  } catch {
    return fallback
  }
}
