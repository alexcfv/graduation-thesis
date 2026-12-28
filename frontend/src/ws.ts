import type { ClientMsg, StateMsg } from './types'

export class SimSocket {
  private ws: WebSocket | null = null
  private queue: ClientMsg[] = []
  private readonly onState: (s: StateMsg) => void
  private readonly onStatus: (connected: boolean) => void

  constructor(onState: (s: StateMsg) => void, onStatus: (connected: boolean) => void) {
    this.onState = onState
    this.onStatus = onStatus
    this.connect()
  }

  private connect(): void {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${proto}://${location.host}/ws`)
    this.ws = ws

    ws.onopen = () => {
      this.onStatus(true)
      while (this.queue.length > 0) {
        const msg = this.queue.shift()
        if (msg) this.ws?.send(JSON.stringify(msg))
      }
    }

    ws.onmessage = (ev: MessageEvent) => {
      const msg = JSON.parse(ev.data as string)
      if (msg?.type === 'state') this.onState(msg as StateMsg)
    }

    ws.onclose = () => {
      this.onStatus(false)
      setTimeout(() => this.connect(), 1000)
    }

    ws.onerror = () => ws.close()
  }

  send(msg: ClientMsg): void {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(msg))
    else this.queue.push(msg)
  }
}
