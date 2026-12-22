import type Phaser from 'phaser'
import { textWidth, wrap, type Brush } from '../core/brush'
import { Pal, TONES, type Tone } from '../core/pal'
import { Panel } from '../core/panel'

/** Что произошло и что изменилось. */
export interface LogEntry {
  text: string
  change?: string
  tone?: Tone
}

interface Row { text: string; change: string; tone: Tone; age: number }

const MAX_LINES = 4
const LINE_HEIGHT = 16
const PADDING = 4
const TEXT_X = 13
const TEXT_WIDTH = 270 - TEXT_X - 9
const GAP = 6
const KEEP = 30
const FLASH_MS = 500

/** Уведомления, 270x72: последние 4 строки, самая новая запись выделена. */
export class LogPanel extends Panel {
  private entries: LogEntry[] = []
  private flash = 0
  private bright = false

  constructor(scene: Phaser.Scene, y: number) {
    super(scene, 0, y, 270, 72)
  }

  write(entry: LogEntry): void {
    this.entries.push(entry)
    this.entries = this.entries.slice(-KEEP)
    this.flash = FLASH_MS
    this.redraw()
  }

  reset(entries: LogEntry[] = []): void {
    this.entries = entries.slice(-KEEP)
    this.flash = entries.length ? FLASH_MS : 0
    this.redraw()
  }

  get last(): LogEntry | undefined {
    return this.entries.at(-1)
  }

  /** Новая запись дважды мигает. */
  tick(delta: number): void {
    if (this.flash <= 0) return
    this.flash = Math.max(0, this.flash - delta)
    const bright = this.flash % 250 > 125
    if (bright === this.bright) return
    this.bright = bright
    this.redraw()
  }

  protected paint(brush: Brush): void {
    brush.box('inset', 0, 0, this.width, this.height)
    const rows = this.visibleRows()
    if (!rows.length) return
    const fresh = rows.filter((row) => row.age === 0).length
    const top = PADDING + (rows.length - fresh) * LINE_HEIGHT
    brush.rect(4, top, this.width - 8, fresh * LINE_HEIGHT, this.bright ? Pal.logFlash : Pal.logFresh)
    brush.rect(4, top, 3, fresh * LINE_HEIGHT, Pal.accent)
    rows.forEach((row, i) => {
      const y = PADDING + i * LINE_HEIGHT + 5
      const color = [Pal.text, Pal.textSoft][row.age] ?? Pal.textOld
      let x = TEXT_X
      if (row.text) x += brush.text(x, y, row.text, color, TEXT_WIDTH) + GAP
      if (row.change) brush.text(x, y, row.change, TONES[row.tone], TEXT_X + TEXT_WIDTH - x)
    })
  }

  private visibleRows(): Row[] {
    const rows: Row[] = []
    for (let age = 0; age < this.entries.length && rows.length < MAX_LINES; age++) {
      rows.unshift(...this.rowsOf(this.entries[this.entries.length - 1 - age], age))
    }
    return rows.slice(-MAX_LINES)
  }

  /** Изменение стоит в конце текста, а если не помещается — на своей строке. */
  private rowsOf(entry: LogEntry, age: number): Row[] {
    const tone = entry.tone ?? 'info'
    const rows: Row[] = wrap(entry.text, TEXT_WIDTH).map((text) => ({ text, change: '', tone, age }))
    if (!entry.change) return rows
    const last = rows.at(-1)
    if (last && textWidth(last.text) + GAP + textWidth(entry.change) <= TEXT_WIDTH) {
      last.change = entry.change
    } else {
      rows.push({ text: '', change: entry.change, tone, age })
    }
    return rows
  }
}
