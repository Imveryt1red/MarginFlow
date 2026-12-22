import Phaser from 'phaser'
import type { Actor } from '../core/actor.ts'
import { Strip } from '../core/strip.ts'
import type { Fx } from '../rules/types.ts'

/** Линия земли: на ней стоят ступни героя и врагов. */
export const GROUND = 206

/** Общая основа экранов верхней половины (270x240). Data — всё, что экрану нужно знать. */
export abstract class GameView<Data = unknown> extends Phaser.GameObjects.Container {
  protected hero?: Actor
  private readonly timers: Phaser.Time.TimerEvent[] = []

  constructor(scene: Phaser.Scene) {
    super(scene, 0, 0)
    this.once(Phaser.GameObjects.Events.DESTROY, () => this.timers.forEach((timer) => timer.remove()))
  }

  /** Показывает новое состояние на том же экране. */
  abstract refresh(data: Data): void

  /** Движение, которое сопровождает событие. Возвращает, сколько миллисекунд его ждать. */
  play(fx: Fx): number {
    const { hero } = this
    if (!hero) return 0
    switch (fx) {
      case 'find':
        this.effect('sparkle', hero.x, hero.y - 4, 7)
        return 400
      case 'heal':
        this.effect('sparkle', hero.x, hero.y - 4, 7)
        return 500
      case 'hurt':
        hero.act('hurt')
        this.effect('hit', hero.x, hero.y - 2)
        return 500
      case 'die':
        hero.act('death')
        return 1300
      default:
        return 0
    }
  }

  /** Здоровье врага на этот момент. */
  showFoe(_health: number): void {}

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
