import Phaser from 'phaser'
import { textWidth, type Brush } from '../core/brush.ts'
import { Pal } from '../core/pal.ts'
import { Panel } from '../core/panel.ts'
import type { ActionId } from '../rules/types.ts'
import type { ButtonInfo } from './button_sets.ts'

const PRESS_SHIFT = 3

export interface ButtonEvents {
  pressed(id: ActionId): void
  denied(reason: string): void
}

/** Кнопка с тремя видами: обычная, нажатая, недоступная. */
export class PixelButton extends Panel {
  private info?: ButtonInfo
  private held = false

  constructor(scene: Phaser.Scene, x: number, y: number, private readonly number: number, private readonly events: ButtonEvents) {
    super(scene, x, y, 129, 46)
    this.setInteractive()
    this.on(Phaser.Input.Events.GAMEOBJECT_POINTER_DOWN, (pointer: Phaser.Input.Pointer) => {
      if (pointer.wasTouch || pointer.leftButtonDown()) this.press()
    })
  }

  setInfo(info: ButtonInfo): void {
    this.info = info
    this.held = false
    this.redraw()
  }

  get enabled(): boolean {
    return this.info?.reason === ''
  }

  press(): void {
    if (!this.info || this.held) return
    this.held = true
    this.redraw()
  }

  /** Действие срабатывает при отпускании, если палец не ушёл с кнопки. */
  release(inside = true): void {
    if (!this.held || !this.info) return
    this.held = false
    this.redraw()
    if (!inside) return
    if (this.info.reason) this.events.denied(this.info.reason)
    else this.events.pressed(this.info.id)
  }

  contains(x: number, y: number): boolean {
    return x >= this.x && y >= this.y && x < this.x + this.width && y < this.y + this.height
  }

  protected paint(brush: Brush): void {
    if (!this.info) return
    const down = this.held && this.enabled
    brush.box(!this.enabled ? 'button_disabled' : down ? 'button_pressed' : 'button_normal', 0, 0, this.width, this.height)
    const shift = down ? PRESS_SHIFT : 0
    const color = !this.enabled ? Pal.textOff : down ? Pal.accent : Pal.text
    // знак и подпись стоят по центру вместе
    const x = Math.max(8, Math.floor((this.width - 16 - 5 - textWidth(this.info.text)) / 2))
    const middle = Math.floor((this.height - 5) / 2) + shift
    brush.icon(this.enabled ? this.info.icon : `${this.info.icon}_off`, x, middle - 8)
    brush.text(x + 21, middle - 3, this.info.text, color, this.width - x - 21 - 6)
    brush.text(this.width - 10, 5 + shift, String(this.number), this.enabled ? Pal.textOld : Pal.textOff)
  }
}
