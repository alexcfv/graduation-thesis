import type { ClientMsg, StateMsg } from './types'

const EDIT_DEBOUNCE_MS = 250
const PARAMS_DEBOUNCE_MS = 500

function fmt(x: number): string {
  if (!Number.isFinite(x)) return ''
  return x.toExponential(4)
}

export class EditorPanel {
  selected: number | null = null
  creating = false
  pendingAddName: string | null = null

  private readonly send: (msg: ClientMsg) => void
  private focused = false
  private editTimer: ReturnType<typeof setTimeout> | null = null
  private paramsTimer: ReturnType<typeof setTimeout> | null = null
  private lastState: StateMsg | null = null

  private readonly title: HTMLElement
  private readonly hint: HTMLElement
  private readonly bodySection: HTMLElement
  private readonly addBodyBtn: HTMLButtonElement
  private readonly nameRow: HTMLElement
  private readonly fName: HTMLInputElement
  private readonly fMass: HTMLInputElement
  private readonly fX: HTMLInputElement
  private readonly fY: HTMLInputElement
  private readonly fVx: HTMLInputElement
  private readonly fVy: HTMLInputElement
  private readonly fSpeed: HTMLInputElement
  private readonly fDir: HTMLInputElement
  private readonly vMag: HTMLElement
  private readonly vDir: HTMLElement
  private readonly removeBtn: HTMLButtonElement
  private readonly createBtn: HTMLButtonElement
  private readonly cancelBtn: HTMLButtonElement
  private readonly fH: HTMLInputElement
  private readonly fEps: HTMLInputElement

  constructor(send: (msg: ClientMsg) => void) {
    this.send = send
    const el = (id: string) => document.getElementById(id) as HTMLElement
    const input = (id: string) => document.getElementById(id) as HTMLInputElement
    const button = (id: string) => document.getElementById(id) as HTMLButtonElement

    this.title = el('panelTitle')
    this.hint = el('hint')
    this.bodySection = el('bodySection')
    this.addBodyBtn = button('addBodyBtn')
    this.nameRow = el('nameRow')
    this.fName = input('fName')
    this.fMass = input('fMass')
    this.fX = input('fX')
    this.fY = input('fY')
    this.fVx = input('fVx')
    this.fVy = input('fVy')
    this.fSpeed = input('fSpeed')
    this.fDir = input('fDir')
    this.vMag = el('vMag')
    this.vDir = el('vDir')
    this.removeBtn = button('removeBtn')
    this.createBtn = button('createBtn')
    this.cancelBtn = button('cancelBtn')
    this.fH = input('fH')
    this.fEps = input('fEps')

    const panel = el('panel')
    panel.addEventListener('focusin', () => {
      this.focused = true
    })
    panel.addEventListener('focusout', () => {
      this.focused = false
    })

    for (const inp of [this.fMass, this.fX, this.fY, this.fVx, this.fVy]) {
      inp.addEventListener('input', () => this.scheduleEdit())
    }
    this.fSpeed.addEventListener('input', () => this.applySlidersToFields())
    this.fDir.addEventListener('input', () => this.applySlidersToFields())
    this.fH.addEventListener('input', () => this.scheduleParams())
    this.fEps.addEventListener('input', () => this.scheduleParams())

    this.addBodyBtn.addEventListener('click', () => this.startCreate())
    this.removeBtn.addEventListener('click', () => {
      if (this.selected === null) return
      this.send({ type: 'remove', index: this.selected })
      this.select(null)
    })
    this.createBtn.addEventListener('click', () => this.commitCreate())
    this.cancelBtn.addEventListener('click', () => {
      this.creating = false
      this.refresh(this.lastState)
    })
  }

  select(index: number | null): void {
    if (this.editTimer !== null) clearTimeout(this.editTimer)
    this.editTimer = null
    this.selected = index
    this.refresh(this.lastState)
  }

  refresh(s: StateMsg | null): void {
    this.lastState = s
    if (s === null) return
    if (this.creating) {
      this.updateChrome(null)
      return
    }
    if (this.selected !== null) {
      const b = s.bodies[this.selected]
      if (!b) {
        this.selected = null
      } else {
        if (!this.focused) {
          this.fMass.value = fmt(b.mass)
          this.fX.value = fmt(b.pos[0])
          this.fY.value = fmt(b.pos[1])
          this.fVx.value = fmt(b.vel[0])
          this.fVy.value = fmt(b.vel[1])
          this.syncSliders(b.vel[0], b.vel[1])
        }
        const v = Math.hypot(b.vel[0], b.vel[1])
        const deg = (Math.atan2(b.vel[1], b.vel[0]) * 180) / Math.PI
        this.vMag.textContent = `${(v / 1000).toFixed(2)} km/s`
        this.vDir.textContent = `${Math.round((deg + 360) % 360)} deg`
      }
    }
    this.updateChrome(this.selected)
    if (!this.focused) {
      this.fH.value = fmt(s.h)
      this.fEps.value = fmt(s.eps)
    }
  }

  private updateChrome(selected: number | null): void {
    const showBody = this.creating || selected !== null
    this.bodySection.classList.toggle('hidden', !showBody)
    this.hint.classList.toggle('hidden', showBody)
    this.nameRow.classList.toggle('hidden', !this.creating)
    this.removeBtn.classList.toggle('hidden', this.creating)
    this.createBtn.classList.toggle('hidden', !this.creating)
    this.cancelBtn.classList.toggle('hidden', !this.creating)
    this.addBodyBtn.classList.toggle('hidden', this.creating)
    if (this.creating) {
      this.title.textContent = 'New body'
    } else {
      const b = this.lastState?.bodies[selected ?? -1]
      this.title.textContent = b ? b.name : 'No body selected'
    }
  }

  private startCreate(): void {
    this.creating = true
    this.selected = null
    this.fName.value = 'Body'
    this.fMass.value = fmt(5.972e23)
    this.fX.value = fmt(2.0e11)
    this.fY.value = fmt(0)
    this.fVx.value = fmt(0)
    this.fVy.value = fmt(2.57e4)
    this.fSpeed.value = '25700'
    this.fDir.value = '90'
    this.vMag.textContent = '25.70 km/s'
    this.vDir.textContent = '90 deg'
    this.refresh(this.lastState)
  }

  private commitCreate(): void {
    const mass = Number(this.fMass.value)
    const x = Number(this.fX.value)
    const y = Number(this.fY.value)
    const vx = Number(this.fVx.value)
    const vy = Number(this.fVy.value)
    if (![mass, x, y, vx, vy].every((n) => Number.isFinite(n)) || mass <= 0) return
    const name = this.fName.value.trim() || 'Body'
    this.send({ type: 'add', name, mass, pos: [x, y], vel: [vx, vy] })
    this.pendingAddName = name
    this.creating = false
    this.refresh(this.lastState)
  }

  private scheduleEdit(): void {
    if (this.creating || this.selected === null) return
    if (this.editTimer !== null) clearTimeout(this.editTimer)
    this.editTimer = setTimeout(() => {
      this.editTimer = null
      this.commitEdit()
    }, EDIT_DEBOUNCE_MS)
  }

  private commitEdit(): void {
    if (this.selected === null) return
    const mass = Number(this.fMass.value)
    const x = Number(this.fX.value)
    const y = Number(this.fY.value)
    const vx = Number(this.fVx.value)
    const vy = Number(this.fVy.value)
    if (![mass, x, y, vx, vy].every((n) => Number.isFinite(n)) || mass <= 0) return
    this.send({
      type: 'edit',
      index: this.selected,
      mass,
      pos: [x, y],
      vel: [vx, vy],
    })
    this.syncSliders(vx, vy)
  }

  private applySlidersToFields(): void {
    const v = Number(this.fSpeed.value)
    const deg = Number(this.fDir.value)
    if (!Number.isFinite(v) || !Number.isFinite(deg)) return
    const rad = (deg * Math.PI) / 180
    this.fVx.value = fmt(v * Math.cos(rad))
    this.fVy.value = fmt(v * Math.sin(rad))
    this.vMag.textContent = `${(v / 1000).toFixed(2)} km/s`
    this.vDir.textContent = `${Math.round(deg % 360)} deg`
    this.scheduleEdit()
  }

  private syncSliders(vx: number, vy: number): void {
    const v = Math.hypot(vx, vy)
    this.fSpeed.value = String(Math.min(60000, Math.round(v)))
    const deg = (Math.atan2(vy, vx) * 180) / Math.PI
    this.fDir.value = String(Math.round((deg + 360) % 360))
  }

  private scheduleParams(): void {
    if (this.paramsTimer !== null) clearTimeout(this.paramsTimer)
    this.paramsTimer = setTimeout(() => {
      this.paramsTimer = null
      const h = Number(this.fH.value)
      const eps = Number(this.fEps.value)
      const msg: Extract<ClientMsg, { type: 'params' }> = { type: 'params' }
      if (Number.isFinite(h)) msg.h = h
      if (Number.isFinite(eps) && eps >= 0) msg.eps = eps
      if (msg.h !== undefined || msg.eps !== undefined) this.send(msg)
    }, PARAMS_DEBOUNCE_MS)
  }
}
