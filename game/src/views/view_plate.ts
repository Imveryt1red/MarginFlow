import type Phaser from 'phaser'
import type { Brush } from '../core/brush.ts'
import { Pal, TONES, type BarColors } from '../core/pal.ts'
import { Panel } from '../core/panel.ts'
import type { Tone } from '../rules/types.ts'

export interface PlateInfo {
  title: string
  right?: string
  /** Заполнение полоски, 0..1. */
  ratio?: number
  colors?: BarColors
  note?: string
  tone?: Tone
}

/** Табличка вверху сцены: заголовок, число справа, полоска и пояснение. */
export class ViewPlate extends Panel {
  private info?: PlateInfo

  constructor(scene: Phaser.Scene, info: PlateInfo) {
    super(scene, 4, 4, 262, 43)
    this.show(info)
  }

  show(info: PlateInfo): void {
    this.info = info
    this.redraw()
  }

  protected paint(brush: Brush): void {
    const info = this.info
    if (!info) return
    const height = 20 + (info.ratio === undefined ? 0 : 11) + (info.note ? 12 : 0)
    brush.box('plate', 0, 0, this.width, height)
    const right = info.right ? brush.textRight(this.width - 8, 7, info.right, Pal.text) + 8 : 0
    brush.text(8, 7, info.title, Pal.accent, this.width - 16 - right)
    let y = 18
    if (info.ratio !== undefined) {
      brush.bar(7, y, this.width - 14, 8, info.ratio, info.colors ?? Pal.progress)
      y += 11
    }
    if (info.note) brush.text(8, y + 1, info.note, info.tone ? TONES[info.tone] : Pal.textSoft, this.width - 16)
  }
}
