import type { BodyState } from './types'

const MIN_SCALE = 1e-11
const MAX_SCALE = 1e-5

export class Camera {
  cx = 0
  cy = 0
  scale = 1.6e-9
  followIndex: number | null = 0

  worldToScreen(x: number, y: number, w: number, h: number): [number, number] {
    return [w / 2 + (x - this.cx) * this.scale, h / 2 - (y - this.cy) * this.scale]
  }

  screenToWorld(sx: number, sy: number, w: number, h: number): [number, number] {
    return [(sx - w / 2) / this.scale + this.cx, (h / 2 - sy) / this.scale + this.cy]
  }

  zoomAt(sx: number, sy: number, factor: number, w: number, h: number): void {
    if (this.followIndex !== null) {
      this.scale = clampScale(this.scale * factor)
      return
    }
    const [wx, wy] = this.screenToWorld(sx, sy, w, h)
    this.scale = clampScale(this.scale * factor)
    this.cx = wx - (sx - w / 2) / this.scale
    this.cy = wy + (sy - h / 2) / this.scale
  }

  panBy(dxPx: number, dyPx: number): void {
    this.cx -= dxPx / this.scale
    this.cy += dyPx / this.scale
    this.followIndex = null
  }

  fit(bodies: BodyState[], w: number, h: number): void {
    if (bodies.length === 0 || w <= 0 || h <= 0) return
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
    this.cx = (minX + maxX) / 2
    this.cy = (minY + maxY) / 2
    const span = Math.max(maxX - minX, maxY - minY, 1)
    this.scale = clampScale((0.85 * Math.min(w, h)) / span)
    this.followIndex = null
  }

  focusBody(index: number | null): void {
    this.followIndex = index
  }

  follow(bodies: BodyState[]): void {
    if (this.followIndex === null) return
    const b = bodies[this.followIndex]
    if (!b) {
      this.followIndex = null
      return
    }
    this.cx = b.pos[0]
    this.cy = b.pos[1]
  }
}

function clampScale(scale: number): number {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale))
}
