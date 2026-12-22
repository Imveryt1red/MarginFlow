/** Игра без картинки: данные, конечный автомат и общие операции. Про Phaser здесь ничего нет. */
import { BALANCE, type ArtifactEffect, type Drop } from '../data/balance.ts'
import type { ItemId } from '../data/ids.ts'
import { anomaly } from './anomaly.ts'
import { base } from './base.ts'
import { combat } from './combat.ts'
import { detector } from './detector.ts'
import { list } from './lists.ts'
import { location } from './location.ts'
import { Random } from './random.ts'
import { itemGain, signed } from './text.ts'
import {
  ACTIONS, type ActionId, type Beat, type Blocked, type Fx, type GameData, type LogEntry, type State,
  type StateName, type StateOf, type Stats, type Tone,
} from './types.ts'

/** Правила одного состояния: что делают кнопки и какие из них недоступны. */
export interface Rules<S extends StateName> {
  act: Record<(typeof ACTIONS)[S][number], (game: Game, state: StateOf<S>) => void>
  blocked(game: Game, state: StateOf<S>): Blocked
}

const RULES: { [S in StateName]: Rules<S> } = { location, detector, anomaly, combat, base, list }

/** Разрешённые переходы автомата. На базу из вылазки ведёт и уход, и гибель. */
export const WAYS: Record<StateName, readonly StateName[]> = {
  base: ['list'],
  list: ['list', 'base', 'location', 'combat'],
  location: ['base', 'detector', 'anomaly', 'combat', 'list'],
  detector: ['location', 'anomaly'],
  anomaly: ['location', 'base'],
  combat: ['location', 'base'],
}

const LOG_KEPT = 4
type Gauge = 'health' | 'stamina' | 'radiation' | 'hunger'
const GAUGES: Record<Gauge, string> = {
  health: 'Здоровье', stamina: 'Выносливость', radiation: 'Радиация', hunger: 'Голод',
}

export class Game {
  readonly data: GameData
  readonly random: Random
  private beats: Beat[] = []

  constructor(data: GameData) {
    this.data = data
    this.random = new Random(data.seed)
  }

  get state(): State {
    return this.data.state
  }

  /** Причины, по которым кнопки сейчас недоступны. */
  blocked(): Blocked {
    return this.rules().blocked(this, this.state)
  }

  /** Нажатие кнопки. Возвращает по порядку всё, что нужно показать. */
  act(id: ActionId): Beat[] {
    this.beats = []
    const action = this.rules().act[id]
    if (!action) throw new Error(`Кнопки ${id} нет в состоянии ${this.state.name}`)
    const reason = this.blocked()[id]
    if (reason) this.say(reason)
    else action(this, this.state)
    this.data.seed = this.random.seed
    return this.beats
  }

  enter(state: State): void {
    const from = this.state.name
    if (!WAYS[from].includes(state.name)) throw new Error(`Нет перехода ${from} → ${state.name}`)
    this.data.state = state
  }

  /** Уведомление и, если нужно, движение на картинке. */
  say(text: string, change?: string, tone?: Tone, fx?: Fx): void {
    const log: LogEntry = { text, ...(change && { change }), ...(tone && { tone }) }
    this.data.log = [...this.data.log, log].slice(-LOG_KEPT)
    this.beat(fx, log)
  }

  /** Движение без уведомления. */
  show(fx: Fx): void {
    this.beat(fx)
  }

  /** Сумма бонуса или минуса со всех надетых артефактов. */
  bonus(kind: keyof ArtifactEffect): number {
    return this.data.worn.reduce((sum, id) => sum + (BALANCE.artifacts[id][kind] ?? 0), 0)
  }

  get stats(): Stats {
    const d = this.data
    return {
      health: d.health, healthMax: this.limit('health'), stamina: d.stamina, staminaMax: this.limit('stamina'),
      radiation: d.radiation, hunger: d.hunger, money: d.money, ammo: this.count('ammo'), day: d.day,
    }
  }

  limit(gauge: Gauge): number {
    if (gauge === 'health') return BALANCE.limits.health + this.bonus('health')
    if (gauge === 'stamina') return BALANCE.limits.stamina + this.bonus('stamina') + BALANCE.armors[this.data.armor].stamina
    return 100
  }

  /** Меняет характеристику в её пределах и возвращает, на сколько она изменилась. */
  change(gauge: Gauge, by: number): number {
    const before = this.data[gauge]
    this.data[gauge] = Math.max(0, Math.min(this.limit(gauge), before + by))
    return this.data[gauge] - before
  }

  /** То же самое, сразу текстом для уведомления. Пусто, если ничего не изменилось. */
  changeText(gauge: Gauge, by: number): string {
    const real = this.change(gauge, by)
    return real === 0 ? '' : signed(GAUGES[gauge], real)
  }

  count(item: ItemId): number {
    return this.data.bag[item] ?? 0
  }

  /** Кладёт предмет или жетоны; отрицательное число — забирает. */
  give(item: ItemId | 'money', count: number): void {
    const next = (item === 'money' ? this.data.money : this.count(item)) + count
    if (next < 0) throw new Error(`Не хватает: ${item}`)
    if (item === 'money') this.data.money = next
    else if (next === 0) delete this.data.bag[item]
    else this.data.bag[item] = next
  }

  /** Случайная добыча из таблицы: сразу в рюкзак, возвращает текст. */
  loot(table: readonly Drop[]): string {
    const drop = table[Number(this.random.weighted(Object.fromEntries(table.map((d, i) => [i, d.weight]))))]
    const count = this.random.between(drop.amount)
    this.give(drop.item, count)
    return itemGain(drop.item, count)
  }

  private rules(): { act: Partial<Record<ActionId, (game: Game, state: State) => void>>; blocked(game: Game, state: State): Blocked } {
    return RULES[this.state.name] as never
  }

  private beat(fx?: Fx, log?: LogEntry): void {
    const { state } = this
    this.beats.push({
      stats: this.stats,
      ...(fx && { fx }), ...(log && { log }), ...(state.name === 'combat' && { foe: state.health }),
    })
  }
}
