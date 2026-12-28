import type { StateMsg } from './types'

export interface Camera {
  scale: number
  cx: number
  cy: number
}

export function fitCamera(state: StateMsg, w: number, h: number): Camera {
  const bodies = state.bodies
  if (bodies.length === 0 || w <= 0 || h <= 0) return { scale: 1e-12, cx: 0, cy: 0 }
  let minX = Infinity
  let maxX = -Infinity
  let minY = Infinity
  let maxY = -Infinity
  for (const b of bodies) {
    if (b.pos[0] < minX) minX = b.pos[0]
    if (b.pos[0] > maxX) maxX = b.pos[0]
    if (b.pos[1] < minY) minY = b.pos[1]
    if (b.pos[1] > maxY) maxY = b.pos[1]
  }
  const cx = (minX + maxX) / 2
  const cy = (minY + maxY) / 2
  const span = Math.max(maxX - minX, maxY - minY, 1)
  const scale = (0.85 * Math.min(w, h)) / span
  return { scale, cx, cy }
}

export function drawScene(
  ctx: CanvasRenderingContext2D,
  state: StateMsg,
  cam: Camera,
  w: number,
  h: number,
): void {
  ctx.clearRect(0, 0, w, h)
  for (const b of state.bodies) {
    const sx = w / 2 + (b.pos[0] - cam.cx) * cam.scale
    const sy = h / 2 - (b.pos[1] - cam.cy) * cam.scale
    ctx.beginPath()
    ctx.arc(sx, sy, b.radius, 0, Math.PI * 2)
    ctx.fillStyle = b.color
    ctx.fill()
    ctx.fillStyle = 'rgba(232, 232, 240, 0.85)'
    ctx.font = '11px system-ui, sans-serif'
    ctx.fillText(b.name, sx + b.radius + 4, sy + 4)
  }
}
