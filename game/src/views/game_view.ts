import Phaser from 'phaser'
import { Strip } from '../core/strip'
import type { ActionId } from '../ui/button_sets'

/** Линия земли: на ней стоят ступни героя и врагов. */
export const GROUND = 206

/** Общая основа экранов верхней половины (270x240). */
export abstract class GameView extends Phaser.GameObjects.Container {
  private readonly timers: Phaser.Time.TimerEvent[] = []

  constructor(scene: Phaser.Scene) {
    super(scene, 0, 0)
    this.once(Phaser.GameObjects.Events.DESTROY, () => this.timers.forEach((timer) => timer.remove()))
  }

  /** Зрительный ответ на кнопку. Правил игры здесь нет. */
  react(_action: ActionId): void {}

  /** Вызывается каждый кадр. */
  tick(_delta: number): void {}

  protected backdrop(name: string): void {
    this.add(new Phaser.GameObjects.Image(this.scene, 0, 0, `backgrounds/${name}`).setOrigin(0))
  }

  /** Отложенное действие. Если экран закрыли раньше, оно не случится. */
  protected later(ms: number, action: () => void): void {
    this.timers.push(this.scene.time.delayedCall(ms, action))
  }

  /** Одноразовый эффект из assets/fx. */
  protected effect(name: string, x: number, y: number, fps = 14): void {
    const fx = new Strip(this.scene, Math.round(x), Math.round(y), `fx/${name}`, fps, false)
    fx.show(`fx/${name}`, fps, false, () => fx.destroy())
    this.add(fx)
  }
}
