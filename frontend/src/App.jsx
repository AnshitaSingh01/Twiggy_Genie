import { useEffect, useRef, useState } from 'react'
import { api, chat } from './api'
import ProfileForm from './ProfileForm.jsx'

function Auth({ onToken }) {
  const [signup, setSignup] = useState(false)
  const [error, setError] = useState('')
  const [login, setLogin] = useState({ email: '', password: '' })
  const send = (path, body) => api(path, null, 'POST', body).then((d) => onToken(d.token)).catch((e) => setError(e.message))
  return (
    <main className="card auth">
      <h1>Twiggy Genie</h1>
      {signup ? <ProfileForm withAccount label="Create account" onSubmit={(b) => send('/api/signup', b)} /> : (
        <form onSubmit={(e) => { e.preventDefault(); send('/api/login', login) }}>
          <label>Email <input type="email" required value={login.email} onChange={(e) => setLogin({ ...login, email: e.target.value })} /></label>
          <label>Password <input type="password" required value={login.password} onChange={(e) => setLogin({ ...login, password: e.target.value })} /></label>
          <button>Log in</button>
        </form>
      )}
      {error && <p className="error">{error}</p>}
      <button className="link" onClick={() => { setSignup(!signup); setError('') }}>
        {signup ? 'I already have an account' : 'Create a new account'}
      </button>
    </main>
  )
}

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition

function speak(text) {
  if (!window.speechSynthesis) return
  window.speechSynthesis.cancel()
  const speech = new SpeechSynthesisUtterance(text.replaceAll('₹', 'rupees '))
  speech.lang = 'en-IN'
  window.speechSynthesis.speak(speech)
}

function Chat({ token, logout }) {
  const [listening, setListening] = useState(false)
  const voice = useRef(false) // speak replies only for spoken requests
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [cart, setCart] = useState(null)
  const [orders, setOrders] = useState([])
  const [profile, setProfile] = useState(null)
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')
  const bottom = useRef(null)

  const fail = (e) => (e.status === 401 ? logout() : setError(e.message))
  const add = (m) => setMessages((list) => [...list, m])

  useEffect(() => {
    api('/api/profile', token).then(setProfile).catch(fail)
    api('/api/cart', token).then(setCart).catch(fail)
    const load = () => api('/api/orders', token).then(setOrders).catch(fail)
    load()
    const timer = setInterval(load, 5000) // live order status
    return () => clearInterval(timer)
  }, [token])

  useEffect(() => { bottom.current?.scrollIntoView() }, [messages])

  async function send(value) {
    if (!value.trim() || busy) return
    setText(''); setBusy(true); setError('')
    add({ role: 'user', text: value })
    try {
      await chat(token, value, (e) => {
        if (e.type === 'tool_call') add({ role: 'tool', name: e.name, detail: e.args })
        if (e.type === 'tool_result') add({ role: 'tool', name: `${e.name} result`, detail: e.result })
        if (e.type === 'cart') setCart(e.cart)
        if (e.type === 'message') { add({ role: 'genie', text: e.text }); if (voice.current) speak(e.text) }
      })
      api('/api/orders', token).then(setOrders).catch(fail)
    } catch (e) { setError(e.message) }
    setBusy(false)
  }

  function listen() {
    window.speechSynthesis?.cancel() // do not record Genie's own voice
    const rec = new Recognition()
    rec.lang = 'en-IN'
    rec.onresult = (e) => { voice.current = true; send(e.results[0][0].transcript) }
    rec.onerror = (e) => setError(`Voice input failed: ${e.error}`)
    rec.onend = () => setListening(false)
    setListening(true)
    rec.start()
  }

  const save = (body) => api('/api/profile', token, 'PUT', body)
    .then((p) => { setProfile(p); setEditing(false); setError('') }).catch(fail)

  return (
    <div className="layout">
      <header>
        <b>Twiggy Genie</b>
        <span>
          <button className="link" onClick={() => setEditing(!editing)}>Profile</button>
          <button className="link" onClick={logout}>Log out</button>
        </span>
      </header>
      <main className="card chat">
        <div className="messages">
          {!messages.length && <p className="muted">Try: “order something spicy under 300 that arrives in 30 minutes”</p>}
          {messages.map((m, i) => m.role === 'tool'
            ? <details key={i}><summary>🔧 {m.name}</summary><pre>{JSON.stringify(m.detail, null, 2)}</pre></details>
            : <div key={i} className={`bubble ${m.role}`}>{m.text}</div>)}
          {busy && <p className="muted">Genie is working…</p>}
          <div ref={bottom} />
        </div>
        {error && <p className="error">{error}</p>}
        <form className="row" onSubmit={(e) => { e.preventDefault(); voice.current = false; send(text) }}>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="What would you like to eat?" />
          {Recognition && <button type="button" onClick={listen} disabled={busy || listening} aria-label="Speak">{listening ? '…' : '🎤'}</button>}
          <button disabled={busy}>Send</button>
        </form>
      </main>
      <aside>
        {editing && profile && <section className="card"><h3>Profile</h3><ProfileForm initial={profile} label="Save" onSubmit={save} /></section>}
        <section className="card">
          <h3>Cart</h3>
          {cart?.items.length ? <>
            <p className="muted">{cart.restaurant.name} · ~{cart.eta_minutes} min</p>
            {cart.items.map((i) => <p key={i.dish_id} className="row between"><span>{i.quantity} × {i.name}</span><span>₹{i.line_total}</span></p>)}
            <p className="row between"><b>Total</b><b>₹{cart.total}</b></p>
            {cart.over_budget && <p className="error">Above your default budget</p>}
          </> : <p className="muted">Your cart is empty</p>}
        </section>
        <section className="card">
          <h3>Orders</h3>
          {!orders.length && <p className="muted">No orders yet</p>}
          {orders.slice(0, 5).map((o) => <p key={o.order_id} className="row between"><span>₹{o.total} · {o.items.map((i) => i.name).join(', ')}</span><b>{o.status.replaceAll('_', ' ')}</b></p>)}
        </section>
      </aside>
    </div>
  )
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const save = (t) => { t ? localStorage.setItem('token', t) : localStorage.removeItem('token'); setToken(t) }
  return token ? <Chat token={token} logout={() => save(null)} /> : <Auth onToken={save} />
}
