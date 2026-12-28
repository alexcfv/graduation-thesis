import './style.css'

const statusEl = document.getElementById('status') as HTMLElement
const logEl = document.getElementById('log') as HTMLElement

const proto = location.protocol === 'https:' ? 'wss' : 'ws'
const ws = new WebSocket(`${proto}://${location.host}/ws`)

ws.addEventListener('open', () => {
  statusEl.textContent = 'connected'
  ws.send(JSON.stringify({ type: 'ping', t: Date.now() }))
})

ws.addEventListener('message', (ev: MessageEvent) => {
  logEl.textContent = `server: ${ev.data}`
})

ws.addEventListener('close', () => {
  statusEl.textContent = 'disconnected'
})

ws.addEventListener('error', () => {
  statusEl.textContent = 'error'
})
