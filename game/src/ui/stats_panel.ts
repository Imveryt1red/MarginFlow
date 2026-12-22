import type Phaser from 'phaser'
import type { Brush } from '../core/brush'
import { Pal, type BarColors } from '../core/pal'
import { Panel } from '../core/panel'

export interface Stats {
  health: number
  stamina: number
  radiation: number
  hunger: number
  money: number
  ammo: number
  day: number
}

const COLUMNS = [5, 138]
const ROWS = [4, 23]
const COLUMN_WIDTH = 127
const LIMIT = 100

/** Характеристики, 270x64: четыре полоски и три счётчика. */
export class StatsPanel extends Panel {
  private stats?: Stats

  constructor(scene: Phaser.Scene, y: number) {
    super(scene, 0, y, 270, 64)
  }

  setStats(stats: Stats): void {
    this.stats = stats
    this.redraw()
  }

  protected paint(brush: Brush): void {
    brush.box('panel', 0, 0, this.width, this.height)
    const s = this.stats
    if (!s) return
    this.bar(brush, 0, 0, 'health', s.health, Pal.health)
    this.bar(brush, 1, 0, 'stamina', s.stamina, Pal.stamina)
    this.bar(brush, 0, 1, 'radiation', s.radiation, Pal.radiation)
    this.bar(brush, 1, 1, 'hunger', s.hunger, Pal.hunger)
    this.counter(brush, 5, 92, 'money', String(s.money))
    this.counter(brush, 100, 70, 'ammo', String(s.ammo))
    this.counter(brush, 173, 92, 'day', `День ${s.day}`)
  }

  private bar(brush: Brush, column: number, row: number, name: string, value: number, colors: BarColors): void {
    const x = COLUMNS[column]
    const y = ROWS[row]
    const width = COLUMN_WIDTH - 19 - 37
    brush.icon(`stat_${name}`, x, y)
    brush.bar(x + 19, y + 3, width, 11, value / LIMIT, colors)
    brush.text(x + 19 + width + 3, y + 5, `${value}/${LIMIT}`, Pal.text, 36)
  }

  private counter(brush: Brush, x: number, width: number, name: string, label: string): void {
    brush.box('inset', x, 42, width, 18)
    brush.icon(`stat_${name}`, x + 2, 43)
    brush.text(x + 22, 48, label, Pal.text, width - 26)
  }
}
