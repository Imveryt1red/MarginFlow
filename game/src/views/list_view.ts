import type Phaser from 'phaser'
import { Actor } from '../core/actor'
import { CAP, overflows, textWidth, wrap, type Brush } from '../core/brush'
import { Pal, TONES, type Tone } from '../core/pal'
import { Panel } from '../core/panel'
import type { ActionId } from '../ui/button_sets'
import { GameView } from './game_view'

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
  selected?: number
}

const ROW_HEIGHT = 19
const HEADER = 50
const FOOTER = 56
const MARGIN = 8

/** Список: торговля, инвентарь, разговор. Строки листаются кнопками. */
export class ListView extends GameView {
  private readonly window: ListWindow

  constructor(scene: Phaser.Scene, data: ListData) {
    super(scene)
    this.window = new ListWindow(scene, data)
    this.add([this.window, new Actor(scene, 27, 43, data.portrait)])
  }

  get rowCount(): number {
    return this.window.list.rows.length
  }

  override react(action: ActionId): void {
    if (action === 'next') this.window.step(1)
    if (action === 'prev') this.window.step(-1)
  }
}

class ListWindow extends Panel {
  private index: number

  constructor(scene: Phaser.Scene, readonly list: ListData) {
    super(scene, 0, 0, 270, 240)
    this.index = list.selected ?? 0
    this.redraw()
  }

  step(delta: number): void {
    const count = this.list.rows.length
    this.index = (this.index + delta + count) % count
    this.redraw()
  }

  protected paint(brush: Brush): void {
    const { rows } = this.list
    brush.box('window', 0, 0, this.width, this.height)
    const top = this.header(brush)
    const bottom = this.height - FOOTER - MARGIN
    const shown = Math.min(Math.floor((bottom - top) / ROW_HEIGHT), rows.length)
    const first = Math.max(0, Math.min(this.index - Math.floor(shown / 2), rows.length - shown))
    for (let i = 0; i < shown; i++) this.row(brush, rows[first + i], top + i * ROW_HEIGHT, first + i === this.index)
    this.footer(brush, rows[this.index], bottom)
  }

  /** Возвращает, где начинаются строки. */
  private header(brush: Brush): number {
    const { title, subtitle, money, intro, rows } = this.list
    const x = MARGIN + 44
    const right = this.width - 14
    brush.box('inset', MARGIN, 7, 38, 38)
    const number = brush.textRight(right, 13, `${this.index + 1}/${rows.length}`, Pal.textOld)
    brush.text(x, 13, title, Pal.accent, right - x - number - 6)
    let limit = right - x
    if (money !== undefined) {
      const width = brush.textRight(right, 30, String(money), Pal.text)
      brush.icon('stat_money', right - width - 19, 25)
      limit -= width + 24
    }
    brush.text(x, 30, subtitle, Pal.textSoft, limit)
    let y = HEADER
    if (intro) {
      for (const line of wrap(intro, this.width - MARGIN * 2 - 8)) {
        brush.text(MARGIN + 4, y + 3, line, Pal.text)
        y += 12
      }
      y += 6
    }
    return y
  }

  private row(brush: Brush, row: ListRow, y: number, active: boolean): void {
    const width = this.width - MARGIN * 2
    const color = active ? Pal.text : Pal.textSoft
    brush.box(active ? 'row_selected' : 'inset', MARGIN, y, width, ROW_HEIGHT - 1)
    let x = MARGIN + 5
    if (row.icon) {
      brush.icon(row.icon, x, y + 1)
      x += 21
    }
    let right = MARGIN + width - 7
    if (row.right) {
      right -= brush.textRight(right, y + 6, row.right, color)
      if (row.price) {
        right -= 18
        brush.icon('stat_money', right, y + 1)
      }
      right -= 5
    }
    brush.text(x, y + 6, row.name, color, right - x)
  }

  private footer(brush: Brush, row: ListRow, y: number): void {
    const x = MARGIN + 7
    const limit = this.width - MARGIN * 2 - 14
    brush.box('inset', MARGIN, y + 2, this.width - MARGIN * 2, FOOTER)
    let line = y + 9
    for (const text of wrap(row.info, limit)) {
      brush.text(x, line, text, Pal.textSoft, limit)
      line += 12
    }
    let at = x
    for (const [text, tone] of row.change ?? []) {
      brush.text(at, line, text, TONES[tone], x + limit - at)
      at += textWidth(text) + 8
    }
    if (line + (row.change ? CAP : CAP - 12) + 2 > y + 2 + FOOTER) overflows.add(`Описание не помещается: ${row.name}`)
  }
}
