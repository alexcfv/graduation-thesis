import type { StateMsg } from './types'

export class TrailStore {
  private trails = new Map<string, [number, number][]>()
  private lastSteps = -1
  private lastPreset = ''
  private readonly maxPoints: number

  constructor(maxPoints = 3000) {
    this.maxPoints = maxPoints
  }

  push(state: StateMsg): void {
    if (state.preset !== this.lastPreset || state.steps < this.lastSteps) {
      this.trails.clear()
      this.lastPreset = state.preset
    }
    if (state.steps === this.lastSteps) return
    this.lastSteps = state.steps
    for (const b of state.bodies) {
      let trail = this.trails.get(b.name)
      if (!trail) {
        trail = []
        this.trails.set(b.name, trail)
      }
      trail.push([b.pos[0], b.pos[1]])
      if (trail.length > this.maxPoints) trail.splice(0, trail.length - this.maxPoints)
    }
  }

  get(name: string): [number, number][] {
    return this.trails.get(name) ?? []
  }

  clear(): void {
    this.trails.clear()
    this.lastSteps = -1
    this.lastPreset = ''
  }
}
