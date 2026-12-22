/** Общие типы: состояния игры, действия, сохранение и то, что видит экран. */
import type {
  AnomalyId, ArmorId, ArtifactId, EnemyId, ItemId, LocationId, MeetingId, PersonId, WeaponId,
} from '../data/ids.ts'

export type Tone = 'good' | 'bad' | 'warn' | 'info'

/** Уведомление: что произошло и что изменилось. */
export interface LogEntry {
  text: string
  change?: string
  tone?: Tone
}

export interface Stats {
  health: number
  healthMax: number
  stamina: number
  staminaMax: number
  radiation: number
  hunger: number
  money: number
  ammo: number
  day: number
}

/** Кнопки каждого состояния, не больше четырёх. */
export const ACTIONS = {
  location: ['explore', 'detector', 'inventory', 'leave'],
  detector: ['left', 'right', 'take', 'stow'],
  anomaly: ['bolt', 'bypass', 'risk', 'retreat'],
  combat: ['attack', 'defend', 'medkit', 'flee'],
  base: ['trade', 'talk', 'rest', 'travel'],
  list: ['prev', 'next', 'select', 'close'],
} as const

export type StateName = keyof typeof ACTIONS
export type ActionId = (typeof ACTIONS)[StateName][number]
/** Действие -> причина, по которой оно сейчас недоступно. */
export type Blocked = Partial<Record<ActionId, string>>

export type ListId = 'buy' | 'sell' | 'bag' | 'travel' | 'people' | 'person' | 'meeting'

export type State =
  | { name: 'base' }
  | { name: 'location' }
  | { name: 'detector' }
  | { name: 'anomaly'; anomaly: AnomalyId; mapped: boolean }
  | {
    name: 'combat'; enemy: EnemyId; health: number
    /** Следующий удар врага будет сильным. */
    strong: boolean
    /** Сколько ходов враг оглушён. */
    stunned: number
    /** Сколько брони съела кислота. */
    corroded: number
  }
  | { name: 'list'; list: ListId; index: number; person?: PersonId; meeting?: MeetingId }

export type StateOf<S extends StateName> = Extract<State, { name: S }>

/** Пойманный сигнал: где артефакт и сколько ходов осталось. */
export interface Signal {
  artifact: ArtifactId
  target: number
  slot: number
  moves: number
}

export type Bag = Partial<Record<ItemId, number>>

export interface QuestProgress {
  /** Номер задания в списке человека. */
  index: number
  taken: boolean
  killed: boolean
}

/** Всё, что попадает в сохранение. */
export interface GameData {
  version: 1
  /** Состояние генератора случайных чисел: перезагрузка не меняет судьбу. */
  seed: number
  health: number
  stamina: number
  radiation: number
  hunger: number
  money: number
  day: number
  weapon: WeaponId
  armor: ArmorId
  worn: ArtifactId[]
  bag: Bag
  shop: { money: number; stock: Bag }
  progress: Record<LocationId, number>
  quests: Record<PersonId, QuestProgress>
  /** Где герой сейчас. null — на базе. */
  place: LocationId | null
  signal: Signal | null
  state: State
  log: LogEntry[]
}

/** Что показать на картинке вместе с уведомлением. */
export type Fx =
  | 'walk' | 'find' | 'hurt' | 'die' | 'heal'
  | 'hit' | 'miss' | 'guard' | 'enemy_dies' | 'enemy_hits' | 'enemy_misses' | 'enemy_blocked'
  | 'bolt' | 'bypass'

/** Один шаг показа: картинка, уведомление и характеристики на этот момент. */
export interface Beat {
  fx?: Fx
  log?: LogEntry
  stats: Stats
  /** Здоровье врага. */
  foe?: number
}

export interface ListRow {
  icon?: string
  name: string
  right?: string
  /** Показать жетон рядом с числом справа. */
  price?: boolean
  info: string
  change?: [string, Tone][]
}

export interface ListData {
  title: string
  subtitle: string
  portrait: string
  /** Жетоны торговца. */
  money?: number
  /** Реплика собеседника над строками. */
  intro?: string
  rows: ListRow[]
  selected: number
}
