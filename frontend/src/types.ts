export interface BodyState {
  name: string
  mass: number
  color: string
  radius: number
  pos: [number, number]
  vel: [number, number]
  acc: [number, number]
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

export interface PresetInfo {
  id: string
  title: string
}
