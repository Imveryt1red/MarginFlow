import type Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import { CAP, overflows, textWidth, wrap, type Brush } from '../core/brush.ts'
import { Pal, TONES } from '../core/pal.ts'
import { Panel } from '../core/panel.ts'
import type { ListData, ListRow } from '../rules/types.ts'
import { GameView } from './game_view.ts'

const ROW_HEIGHT = 19
const HEADER = 50
const FOOTER = 56
const MARGIN = 8

/** Список: торговля, инвентарь, разговор. Строки листаются кнопками. */
export class ListView extends GameView<ListData> {
  private readonly window: ListWindow
  private readonly portrait: Actor

  constructor(scene: Phaser.Scene, private shown: ListData) {
    super(scene)
    this.window = new ListWindow(scene, shown)
    this.portrait = new Actor(scene, 27, 43, shown.portrait)
    this.add([this.window, this.portrait])
  }

  refresh(list: ListData): void {
    if (list.portrait !== this.shown.portrait) this.portrait.setActor(list.portrait)
    this.shown = list
    this.window.show(list)
  }
}

class ListWindow extends Panel {
  constructor(scene: Phaser.Scene, private list: ListData) {
    super(scene, 0, 0, 270, 240)
    this.redraw()
  }

  show(list: ListData): void {
    this.list = list
    this.redraw()
  }

  protected paint(brush: Brush): void {
    const { rows, selected } = this.list
    brush.box('window', 0, 0, this.width, this.height)
    const top = this.header(brush)
    const bottom = this.height - FOOTER - MARGIN
    const shown = Math.min(Math.floor((bottom - top) / ROW_HEIGHT), rows.length)
    const first = Math.max(0, Math.min(selected - Math.floor(shown / 2), rows.length - shown))
    for (let i = 0; i < shown; i++) this.row(brush, rows[first + i], top + i * ROW_HEIGHT, first + i === selected)
    this.footer(brush, rows[selected], bottom)
  }

  /** Возвращает, где начинаются строки. */
  private header(brush: Brush): number {
    const { title, subtitle, money, intro, rows, selected } = this.list
    const x = MARGIN + 44
    const right = this.width - 14
    brush.box('inset', MARGIN, 7, 38, 38)
    const number = brush.textRight(right, 13, `${selected + 1}/${rows.length}`, Pal.textOld)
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
