import Phaser from 'phaser'
import type { ButtonInfo } from './button_sets.ts'
import { PixelButton, type ButtonEvents } from './pixel_button.ts'

const PLACES = [[4, 4], [137, 4], [4, 54], [137, 54]]

/** Сетка кнопок 2x2, 270x104. Работает от касания, мыши и клавиш 1–4. */
export class ButtonPanel {
  readonly buttons: PixelButton[]
  /** Какой палец какую кнопку держит. */
  private readonly touches = new Map<number, PixelButton>()

  constructor(scene: Phaser.Scene, top: number, events: ButtonEvents) {
    this.buttons = PLACES.map(([x, y], i) => scene.add.existing(new PixelButton(scene, x, top + y, i + 1, events)))

    scene.input.on(Phaser.Input.Events.GAMEOBJECT_DOWN, (pointer: Phaser.Input.Pointer, target: unknown) => {
      if (target instanceof PixelButton) this.touches.set(pointer.id, target)
    })
    const lift = (pointer: Phaser.Input.Pointer) => {
      const button = this.touches.get(pointer.id)
      this.touches.delete(pointer.id)
      button?.release(!pointer.wasCanceled && button.contains(pointer.x, pointer.y))
    }
    scene.input.on(Phaser.Input.Events.POINTER_UP, lift)
    scene.input.on(Phaser.Input.Events.POINTER_UP_OUTSIDE, lift)

    scene.input.keyboard?.on('keydown', (event: KeyboardEvent) => {
      if (!event.repeat) this.byKey(event)?.press()
    })
    scene.input.keyboard?.on('keyup', (event: KeyboardEvent) => this.byKey(event)?.release())
    // Игру свернули с зажатой кнопкой: нажатие отменяется.
    scene.game.events.on(Phaser.Core.Events.BLUR, () => this.buttons.forEach((button) => button.release(false)))
  }

  setButtons(list: ButtonInfo[]): void {
    this.touches.clear()
    this.buttons.forEach((button, i) => button.setInfo(list[i]))
  }

  private byKey(event: KeyboardEvent): PixelButton | undefined {
    const digit = /^(?:Digit|Numpad)([1-4])$/.exec(event.code)
    return digit ? this.buttons[Number(digit[1]) - 1] : undefined
  }
}
