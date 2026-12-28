import type { StateMsg } from './types'

const MAX_SAMPLES = 3000
const DAY = 86400

interface Sample {
  t: number
  rel: number
}

function fmtSci(x: number): string {
  if (!Number.isFinite(x)) return '-'
  return (x >= 0 ? '+' : '') + x.toExponential(2)
}

function fmtDays(seconds: number | null): string {
  if (seconds === null || !Number.isFinite(seconds)) return '-'
  const d = seconds / DAY
  if (d < 999) return `${d.toFixed(2)} d`
  return `${(d / 365.25).toFixed(2)} yr`
}

export class Diagnostics {
  private history: Sample[] = []
  private lastE0 = NaN

  private readonly dE: HTMLElement
  private readonly dP: HTMLElement
  private readonly dL: HTMLElement
  private readonly chartCtx: CanvasRenderingContext2D
  private readonly verif: HTMLElement
  private readonly verifTitle: HTMLElement
  private readonly verifTheory: HTMLElement
  private readonly verifMeasured: HTMLElement
  private readonly verifRevs: HTMLElement
  private readonly verifBar: HTMLElement

  constructor() {
    const el = (id: string) => document.getElementById(id) as HTMLElement
    this.dE = el('dE')
    this.dP = el('dP')
    this.dL = el('dL')
    const chart = document.getElementById('chart') as HTMLCanvasElement
    this.chartCtx = chart.getContext('2d') as CanvasRenderingContext2D
    this.verif = el('verif')
    this.verifTitle = el('verifTitle')
    this.verifTheory = el('verifTheory')
    this.verifMeasured = el('verifMeasured')
    this.verifRevs = el('verifRevs')
    this.verifBar = el('verifBar')
  }

  update(s: StateMsg): void {
    if (s.E0 !== this.lastE0) {
      this.lastE0 = s.E0
      this.history = []
    }
    if (s.E0 !== 0 && Number.isFinite(s.E)) {
      this.history.push({ t: s.t, rel: (s.E - s.E0) / Math.abs(s.E0) })
      if (this.history.length > MAX_SAMPLES) {
        this.history.splice(0, this.history.length - MAX_SAMPLES)
      }
      this.dE.textContent = fmtSci((s.E - s.E0) / Math.abs(s.E0))
    } else {
      this.dE.textContent = '-'
    }
    this.dP.textContent = fmtSci(s.P)
    this.dL.textContent = fmtSci(s.L)
    this.drawChart()
    this.updateVerif(s)
  }

  private drawChart(): void {
    const ctx = this.chartCtx
    const chart = ctx.canvas
    const w = chart.width
    const h = chart.height
    ctx.clearRect(0, 0, w, h)
    if (this.history.length < 2) return

    let min = Infinity
    let max = -Infinity
    for (const s of this.history) {
      if (s.rel < min) min = s.rel
      if (s.rel > max) max = s.rel
    }
    if (min === max) {
      min -= 1e-15
      max += 1e-15
    }
    const pad = (max - min) * 0.15
    min -= pad
    max += pad

    const t0 = this.history[0].t
    const t1 = this.history[this.history.length - 1].t
    const span = t1 - t0
    const xOf = (i: number): number =>
      span > 1e-9 ? ((this.history[i].t - t0) / span) * (w - 2) + 1 : (i / (this.history.length - 1)) * (w - 2) + 1
    const yOf = (v: number): number => h - 2 - ((v - min) / (max - min)) * (h - 4)

    if (min <= 0 && 0 <= max) {
      ctx.strokeStyle = 'rgba(136, 136, 168, 0.5)'
      ctx.lineWidth = 1
      ctx.setLineDash([3, 3])
      ctx.beginPath()
      ctx.moveTo(0, yOf(0))
      ctx.lineTo(w, yOf(0))
      ctx.stroke()
      ctx.setLineDash([])
    }

    ctx.strokeStyle = '#7ec8a0'
    ctx.lineWidth = 1.5
    ctx.beginPath()
    for (let i = 0; i < this.history.length; i++) {
      const x = xOf(i)
      const y = yOf(this.history[i].rel)
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()
  }

  private updateVerif(s: StateMsg): void {
    const v = s.verif
    if (!v) {
      this.verif.hidden = true
      return
    }
    this.verif.hidden = false
    this.verifTitle.textContent = `Orbit: ${v.names[0]} around ${v.names[1]}`
    this.verifTheory.textContent = fmtDays(v.theory_period)
    if (v.last_period !== null) {
      const mean = v.mean_period !== null ? `, mean ${fmtDays(v.mean_period)}` : ''
      this.verifMeasured.textContent = `${fmtDays(v.last_period)}${mean}`
    } else {
      this.verifMeasured.textContent = 'measuring...'
    }
    const progress = Math.min(1, Math.abs(v.theta) / (2 * Math.PI))
    this.verifRevs.textContent = `${v.periods.length} rev`
    this.verifBar.style.width = `${(progress * 100).toFixed(1)}%`
  }
}
