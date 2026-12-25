const BASE = import.meta.env.VITE_API_URL || ''
const headers = (token) => ({ 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }) })

export async function api(path, token, method = 'GET', body) {
  const res = await fetch(BASE + path, { method, headers: headers(token), body: body && JSON.stringify(body) })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const msg = data.message || (Array.isArray(data.detail) ? data.detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join(', ') : data.detail)
    throw Object.assign(new Error(msg || 'Request failed'), { status: res.status })
  }
  return data
}

// EventSource cannot send an Authorization header, so read the stream with fetch
export async function chat(token, text, onEvent) {
  const res = await fetch(BASE + '/api/chat', { method: 'POST', headers: headers(token), body: JSON.stringify({ text }) })
  if (!res.ok) throw new Error('Chat request failed. Try logging in again.')
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) return
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop()
    for (const part of parts) if (part.startsWith('data: ')) onEvent(JSON.parse(part.slice(6)))
  }
}
