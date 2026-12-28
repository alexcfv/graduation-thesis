import type { Camera } from './camera'
import type { TrailStore } from './trails'
import type { StateMsg } from './types'

const AU = 1.496e11
const V_REF = 30000
const A_REF = 6e-3
const ARROW_REF_PX = 40

const VEL_COLOR = '#7ec8ff'
const ACC_COLOR = '#ffb07a'

export interface RenderOptions {
  showVelocity: boolean
  velocityScale: number
  showAcceleration: boolean
  accelerationScale: number
  selected: number | null
}

export function hexToRgba(hex: string, alpha: number): string {
  const n = parseInt(hex.slice(1), 16)
  if (Number.isNaN(n)) return `rgba(200, 200, 220, ${alpha})`
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`
}

export function drawScene(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  cam: Camera,
  trails: TrailStore,
  opts: RenderOptions,
  w: number,
  h: number,
): void {
  ctx.clearRect(0, 0, w, h)
  const screen: [number, number][] = state.bodies.map((b) =>
    cam.worldToScreen(b.pos[0], b.pos[1], w, h),
  )

  drawTrails(ctx, state, cam, trails, w, h)
  drawBodies(ctx, state, screen, opts.selected)
  drawLabels(ctx, state, screen)
  if (opts.showVelocity) drawVectors(ctx, state, screen, 'vel', opts.velocityScale)
  if (opts.showAcceleration) drawVectors(ctx, state, screen, 'acc', opts.accelerationScale)
  drawScaleBar(ctx, cam, w, h)
}

function drawTrails(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  cam: Camera,
  trails: TrailStore,
  w: number,
  h: number,
): void {
  ctx.lineWidth = 1
  for (const b of state.bodies) {
    const points = trails.get(b.name)
    if (points.length < 2) continue
    ctx.strokeStyle = hexToRgba(b.color, 0.35)
    ctx.beginPath()
    let lastX = -1e9
    let lastY = -1e9
    let started = false
    for (const p of points) {
      const [sx, sy] = cam.worldToScreen(p[0], p[1], w, h)
      const dx = sx - lastX
      const dy = sy - lastY
      if (started && dx * dx + dy * dy < 2.25) continue
      if (!started) {
        ctx.moveTo(sx, sy)
        started = true
      } else {
        ctx.lineTo(sx, sy)
      }
      lastX = sx
      lastY = sy
    }
    ctx.stroke()
  }
}

function drawBodies(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  screen: [number, number][],
  selected: number | null,
): void {
  for (let i = 0; i < state.bodies.length; i++) {
    const b = state.bodies[i]
    const [sx, sy] = screen[i]
    if (sx < -100 || sx > ctx.canvas.width + 100 || sy < -100 || sy > ctx.canvas.height + 100)
      continue
    if (b.mass > 1e29) {
      const glow = ctx.createRadialGradient(sx, sy, 0, sx, sy, b.radius * 3)
      glow.addColorStop(0, hexToRgba(b.color, 0.5))
      glow.addColorStop(1, hexToRgba(b.color, 0))
      ctx.fillStyle = glow
      ctx.beginPath()
      ctx.arc(sx, sy, b.radius * 3, 0, Math.PI * 2)
      ctx.fill()
    }
    ctx.beginPath()
    ctx.arc(sx, sy, b.radius, 0, Math.PI * 2)
    ctx.fillStyle = b.color
    ctx.fill()
    if (i === selected) {
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.9)'
      ctx.lineWidth = 1.5
      ctx.setLineDash([4, 3])
      ctx.beginPath()
      ctx.arc(sx, sy, b.radius + 6, 0, Math.PI * 2)
      ctx.stroke()
      ctx.setLineDash([])
    }
  }
}

function drawLabels(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  screen: [number, number][],
): void {
  ctx.font = '11px system-ui, sans-serif'
  ctx.fillStyle = 'rgba(232, 232, 240, 0.85)'
  for (let i = 0; i < state.bodies.length; i++) {
    const [sx, sy] = screen[i]
    let hidden = false
    for (let j = 0; j < state.bodies.length; j++) {
      if (j === i || state.bodies[j].mass <= state.bodies[i].mass) continue
      const dx = sx - screen[j][0]
      const dy = sy - screen[j][1]
      if (dx * dx + dy * dy < 256) {
        hidden = true
        break
      }
    }
    if (hidden) continue
    ctx.fillText(state.bodies[i].name, sx + state.bodies[i].radius + 4, sy + 4)
  }
}

function drawVectors(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  screen: [number, number][],
  kind: 'vel' | 'acc',
  multiplier: number,
): void {
  const color = kind === 'vel' ? VEL_COLOR : ACC_COLOR
  const ref = kind === 'vel' ? V_REF : A_REF
  ctx.strokeStyle = color
  ctx.fillStyle = color
  ctx.lineWidth = 1.5
  for (let i = 0; i < state.bodies.length; i++) {
    const b = state.bodies[i]
    const vec = kind === 'vel' ? b.vel : b.acc
    const mag = Math.hypot(vec[0], vec[1])
    if (!Number.isFinite(mag) || mag === 0) continue
    const lenPx = (mag / ref) * ARROW_REF_PX * multiplier
    if (lenPx < 6) continue
    const ux = vec[0] / mag
    const uy = -vec[1] / mag
    const [sx, sy] = screen[i]
    const tx = sx + ux * lenPx
    const ty = sy + uy * lenPx
    drawArrow(ctx, sx, sy, tx, ty, ux, uy)
  }
}

function drawArrow(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  tx: number,
  ty: number,
  ux: number,
  uy: number,
): void {
  ctx.beginPath()
  ctx.moveTo(sx, sy)
  ctx.lineTo(tx, ty)
  ctx.stroke()
  const backX = tx - 7 * ux
  const backY = ty - 7 * uy
  const px = -uy
  const py = ux
  ctx.beginPath()
  ctx.moveTo(tx, ty)
  ctx.lineTo(backX + 3 * px, backY + 3 * py)
  ctx.moveTo(tx, ty)
  ctx.lineTo(backX - 3 * px, backY - 3 * py)
  ctx.stroke()
}

function drawScaleBar(
  ctx: CanvasRenderingContext2D,
  cam: Camera,
  w: number,
  h: number,
): void {
  const targetAu = 140 / cam.scale / AU
  const nice = niceNumber(targetAu)
  const px = nice * AU * cam.scale
  if (px < 20 || px > w) return
  const x1 = w - 24
  const x0 = x1 - px
  const y = h - 24
  ctx.strokeStyle = 'rgba(232, 232, 240, 0.7)'
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(x0, y)
  ctx.lineTo(x1, y)
  ctx.moveTo(x0, y - 5)
  ctx.lineTo(x0, y + 5)
  ctx.moveTo(x1, y - 5)
  ctx.lineTo(x1, y + 5)
  ctx.stroke()
  ctx.font = '12px ui-monospace, monospace'
  ctx.fillStyle = 'rgba(232, 232, 240, 0.7)'
  const label = nice >= 0.01 ? String(nice) : nice.toExponential(0)
  ctx.fillText(`${label} AU`, x0, y - 10)
}

function niceNumber(value: number): number {
  const exponent = Math.floor(Math.log10(value))
  const base = value / 10 ** exponent
  const mantissa = base >= 5 ? 5 : base >= 2 ? 2 : 1
  return mantissa * 10 ** exponent
}
