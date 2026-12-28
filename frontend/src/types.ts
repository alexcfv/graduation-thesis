export interface BodyState {
  name: string
  mass: number
  color: string
  radius: number
  pos: [number, number]
  vel: [number, number]
  acc: [number, number]
}

export interface VerifInfo {
  i: number
  j: number
  names: [string, string]
  theta: number
  periods: number[]
  last_period: number | null
  mean_period: number | null
  theory_period: number
}

export interface StateMsg {
  type: 'state'
  t: number
  steps: number
  running: boolean
  speed: number
  h: number
  eps: number
  preset: string
  E: number
  E0: number
  P: number
  L: number
  bodies: BodyState[]
  verif?: VerifInfo
}

export type ClientMsg =
  | { type: 'play' }
  | { type: 'pause' }
  | { type: 'speed'; value: number }
  | { type: 'preset'; id: string }
  | { type: 'reset' }
  | { type: 'edit'; index: number; mass: number; pos: [number, number]; vel: [number, number] }
  | { type: 'add'; name: string; mass: number; pos: [number, number]; vel: [number, number] }
  | { type: 'remove'; index: number }
  | { type: 'params'; h?: number; eps?: number }
  | { type: 'verify'; i: number | null; j?: number }

export interface PresetInfo {
  id: string
  title: string
}
