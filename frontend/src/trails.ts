import type { StateMsg } from './types'

export class TrailStore {
  private trails: [number, number][][] = []
  private signature = ''
  private lastSteps = -1
  private readonly maxPoints: number

  constructor(maxPoints = 3000) {
    this.maxPoints = maxPoints
  }

  push(state: StateMsg): void {
    const sig = `${state.preset}|${state.bodies.map((b) => b.name).join(',')}`
    if (sig !== this.signature || state.steps < this.lastSteps) {
      this.signature = sig
      this.lastSteps = state.steps
      this.trails = state.bodies.map((b) => [[b.pos[0], b.pos[1]]] as [number, number][])
      return
    }
    if (state.steps === this.lastSteps) return
    this.lastSteps = state.steps
    for (let i = 0; i < state.bodies.length; i++) {
      const trail = this.trails[i] ?? (this.trails[i] = [])
      trail.push([state.bodies[i].pos[0], state.bodies[i].pos[1]])
      if (trail.length > this.maxPoints) trail.splice(0, trail.length - this.maxPoints)
    }
  }

  get(index: number): [number, number][] {
    return this.trails[index] ?? []
  }

  clear(): void {
    this.trails = []
    this.signature = ''
    this.lastSteps = -1
  }
}
