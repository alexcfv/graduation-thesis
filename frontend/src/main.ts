import './style.css'
import type { PresetInfo, StateMsg } from './types'
import { SimSocket } from './ws'
import { drawScene, fitCamera } from './render'

const canvas = document.getElementById('canvas') as HTMLCanvasElement
const ctx = canvas.getContext('2d') as CanvasRenderingContext2D
const playBtn = document.getElementById('play') as HTMLButtonElement
const presetSelect = document.getElementById('preset') as HTMLSelectElement
const resetBtn = document.getElementById('reset') as HTMLButtonElement
const speedInput = document.getElementById('speed') as HTMLInputElement
const speedLabel = document.getElementById('speedLabel') as HTMLElement
const clockEl = document.getElementById('clock') as HTMLElement
const connEl = document.getElementById('conn') as HTMLElement

const SPEED_MIN_DAYS = 0.1
const SPEED_RATIO = 3650

let state: StateMsg | null = null
let dragging = false

const socket = new SimSocket(onState, onStatus)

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
  if (!dragging) {
    speedInput.value = String(Math.round(daysToSlider(s.speed)))
    speedLabel.textContent = fmtSpeed(s.speed)
  }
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

playBtn.addEventListener('click', () => {
  if (state?.running) socket.send({ type: 'pause' })
  else socket.send({ type: 'play' })
})

resetBtn.addEventListener('click', () => socket.send({ type: 'reset' }))

presetSelect.addEventListener('change', () => {
  socket.send({ type: 'preset', id: presetSelect.value })
})

speedInput.addEventListener('pointerdown', () => {
  dragging = true
})
speedInput.addEventListener('pointerup', () => {
  dragging = false
})
speedInput.addEventListener('input', () => {
  const days = sliderToDays(Number(speedInput.value))
  speedLabel.textContent = fmtSpeed(days)
  socket.send({ type: 'speed', value: days })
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
    drawScene(ctx, state, fitCamera(state, cssW, cssH), cssW, cssH)
  }
  requestAnimationFrame(frame)
}

void loadPresets()
resize()
requestAnimationFrame(frame)
