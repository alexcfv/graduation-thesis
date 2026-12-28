import './style.css'
import type { PresetInfo, StateMsg } from './types'
import { SimSocket } from './ws'
import { drawScene, type RenderOptions } from './render'
import { Camera } from './camera'
import { TrailStore } from './trails'
import { EditorPanel } from './panel'
import { Diagnostics } from './charts'

const canvas = document.getElementById('canvas') as HTMLCanvasElement
const ctx = canvas.getContext('2d') as CanvasRenderingContext2D
const playBtn = document.getElementById('play') as HTMLButtonElement
const presetSelect = document.getElementById('preset') as HTMLSelectElement
const resetBtn = document.getElementById('reset') as HTMLButtonElement
const speedInput = document.getElementById('speed') as HTMLInputElement
const speedLabel = document.getElementById('speedLabel') as HTMLElement
const clockEl = document.getElementById('clock') as HTMLElement
const connEl = document.getElementById('conn') as HTMLElement
const focusSelect = document.getElementById('focus') as HTMLSelectElement
const fitBtn = document.getElementById('fit') as HTMLButtonElement
const velChk = document.getElementById('velChk') as HTMLInputElement
const velScale = document.getElementById('velScale') as HTMLInputElement
const accChk = document.getElementById('accChk') as HTMLInputElement
const accScale = document.getElementById('accScale') as HTMLInputElement

const SPEED_MIN_DAYS = 0.1
const SPEED_RATIO = 3650

const cam = new Camera()
const trails = new TrailStore(3000)
const opts: RenderOptions = {
  showVelocity: true,
  velocityScale: 1,
  showAcceleration: false,
  accelerationScale: 1,
  selected: null,
}

let state: StateMsg | null = null
let lastPreset = ''
let bodySig = ''
let speedDragging = false
let dragDist = 0
let lastX = 0
let lastY = 0

const socket = new SimSocket(onState, onStatus)
const panel = new EditorPanel((msg) => socket.send(msg))
const diag = new Diagnostics()

function sliderToDays(value: number): number {
  return SPEED_MIN_DAYS * SPEED_RATIO ** (value / 1000)
}

function daysToSlider(days: number): number {
  return (Math.log(days / SPEED_MIN_DAYS) / Math.log(SPEED_RATIO)) * 1000
}

function fmtSpeed(days: number): string {
  if (days < 10) return `${days.toFixed(1)} d/s`
  return `${Math.round(days)} d/s`
}

function fmtTime(t: number): string {
  const days = t / 86400
  if (days < 999) return `T+ ${days.toFixed(2)} d`
  return `T+ ${(days / 365.25).toFixed(2)} yr`
}

function onStatus(connected: boolean): void {
  connEl.textContent = connected ? 'connected' : 'reconnecting...'
  connEl.className = connected ? 'ok' : 'err'
}

function onState(s: StateMsg): void {
  state = s
  playBtn.textContent = s.running ? 'Pause' : 'Play'
  clockEl.textContent = fmtTime(s.t)
  presetSelect.value = s.preset

  const sig = `${s.preset}|${s.bodies.map((b) => b.name).join(',')}`
  if (s.preset !== lastPreset) {
    lastPreset = s.preset
    bodySig = sig
    panel.select(null)
    rebuildFocusOptions(s)
    cam.focusBody(s.bodies.length > 0 ? 0 : null)
    focusSelect.value = '0'
  } else if (sig !== bodySig) {
    bodySig = sig
    rebuildFocusOptions(s)
    if (cam.followIndex !== null && cam.followIndex >= s.bodies.length) {
      cam.focusBody(null)
      focusSelect.value = 'free'
    } else if (cam.followIndex !== null) {
      focusSelect.value = String(cam.followIndex)
    }
  }

  trails.push(s)
  panel.refresh(s)
  diag.update(s)
  if (panel.pendingAddName) {
    const idx = s.bodies.findIndex((b) => b.name === panel.pendingAddName)
    if (idx >= 0) panel.select(idx)
    panel.pendingAddName = null
  }
  if (!speedDragging) {
    speedInput.value = String(Math.round(daysToSlider(s.speed)))
    speedLabel.textContent = fmtSpeed(s.speed)
  }
}

function rebuildFocusOptions(s: StateMsg): void {
  focusSelect.innerHTML = ''
  s.bodies.forEach((b, i) => {
    const opt = document.createElement('option')
    opt.value = String(i)
    opt.textContent = b.name
    focusSelect.appendChild(opt)
  })
  const free = document.createElement('option')
  free.value = 'free'
  free.textContent = 'Free camera'
  focusSelect.appendChild(free)
}

async function loadPresets(): Promise<void> {
  const res = await fetch('/api/presets')
  const presets: PresetInfo[] = await res.json()
  for (const p of presets) {
    const opt = document.createElement('option')
    opt.value = p.id
    opt.textContent = p.title
    presetSelect.appendChild(opt)
  }
}

function findBodyAt(sx: number, sy: number): number | null {
  if (!state) return null
  let best = -1
  let bestDist = Infinity
  for (let i = 0; i < state.bodies.length; i++) {
    const b = state.bodies[i]
    const [bx, by] = cam.worldToScreen(b.pos[0], b.pos[1], cssW, cssH)
    const d = Math.hypot(bx - sx, by - sy)
    const threshold = Math.max(12, b.radius + 6)
    if (d < threshold && d < bestDist) {
      best = i
      bestDist = d
    }
  }
  return best >= 0 ? best : null
}

playBtn.addEventListener('click', () => {
  if (state?.running) socket.send({ type: 'pause' })
  else socket.send({ type: 'play' })
})

resetBtn.addEventListener('click', () => socket.send({ type: 'reset' }))

presetSelect.addEventListener('change', () => {
  socket.send({ type: 'preset', id: presetSelect.value })
})

fitBtn.addEventListener('click', () => {
  if (state) {
    cam.fit(state.bodies, cssW, cssH)
    focusSelect.value = 'free'
  }
})

focusSelect.addEventListener('change', () => {
  if (focusSelect.value === 'free') cam.focusBody(null)
  else cam.focusBody(Number(focusSelect.value))
})

velChk.addEventListener('change', () => {
  opts.showVelocity = velChk.checked
})
velScale.addEventListener('input', () => {
  opts.velocityScale = Number(velScale.value)
})
accChk.addEventListener('change', () => {
  opts.showAcceleration = accChk.checked
})
accScale.addEventListener('input', () => {
  opts.accelerationScale = Number(accScale.value)
})

speedInput.addEventListener('pointerdown', () => {
  speedDragging = true
})
speedInput.addEventListener('pointerup', () => {
  speedDragging = false
})
speedInput.addEventListener('input', () => {
  const days = sliderToDays(Number(speedInput.value))
  speedLabel.textContent = fmtSpeed(days)
  socket.send({ type: 'speed', value: days })
})

canvas.addEventListener(
  'wheel',
  (e: WheelEvent) => {
    e.preventDefault()
    const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15
    cam.zoomAt(e.offsetX, e.offsetY, factor, cssW, cssH)
  },
  { passive: false },
)

canvas.addEventListener('pointerdown', (e: PointerEvent) => {
  canvas.setPointerCapture(e.pointerId)
  lastX = e.offsetX
  lastY = e.offsetY
  dragDist = 0
})

canvas.addEventListener('pointermove', (e: PointerEvent) => {
  if (e.buttons !== 1) return
  const dx = e.offsetX - lastX
  const dy = e.offsetY - lastY
  lastX = e.offsetX
  lastY = e.offsetY
  dragDist += Math.hypot(dx, dy)
  if (dx !== 0 || dy !== 0) {
    cam.panBy(dx, dy)
    focusSelect.value = 'free'
  }
})

canvas.addEventListener('pointerup', (e: PointerEvent) => {
  if (dragDist < 5) {
    panel.select(findBodyAt(e.offsetX, e.offsetY))
  }
})

canvas.addEventListener('dblclick', (e: MouseEvent) => {
  const i = findBodyAt(e.offsetX, e.offsetY)
  if (i !== null) {
    cam.focusBody(i)
    focusSelect.value = String(i)
  }
})

let cssW = 0
let cssH = 0

function resize(): void {
  const dpr = window.devicePixelRatio || 1
  cssW = canvas.clientWidth
  cssH = canvas.clientHeight
  canvas.width = Math.round(cssW * dpr)
  canvas.height = Math.round(cssH * dpr)
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
}

window.addEventListener('resize', resize)

function frame(): void {
  if (state && cssW > 0 && cssH > 0) {
    cam.follow(state.bodies)
    opts.selected = panel.selected
    drawScene(ctx, state, cam, trails, opts, cssW, cssH)
  }
  requestAnimationFrame(frame)
}

void loadPresets()
resize()
requestAnimationFrame(frame)
