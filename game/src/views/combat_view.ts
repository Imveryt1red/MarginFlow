import Phaser from 'phaser'
import { Actor } from '../core/actor'
import { Pal } from '../core/pal'
import type { ActionId } from '../ui/button_sets'
import { GameView, GROUND } from './game_view'
import { ViewPlate } from './view_plate'

export interface CombatData {
  background: string
  enemy: string
  title: string
  health: number
  healthMax: number
  /** Особенность врага. */
  trait: string
  /** Враг готовит сильный удар. */
  warning?: boolean
}

const HERO_X = 74
const ENEMY_X = 190

/** Бой: герой слева, враг справа, табличка врага сверху. */
export class CombatView extends GameView {
  private readonly hero: Actor
  private readonly enemy: Actor
  private busy = false

  constructor(scene: Phaser.Scene, data: CombatData) {
    super(scene)
    this.backdrop(data.background)
    this.enemy = new Actor(scene, ENEMY_X, GROUND, data.enemy)
    this.hero = new Actor(scene, HERO_X, GROUND, 'hero')
    const alert = new Phaser.GameObjects.Image(scene, ENEMY_X - 8, GROUND - this.enemy.size - 18, 'icons/btn_alert')
    this.add([
      this.enemy, this.hero, alert.setOrigin(0).setVisible(data.warning ?? false),
      new ViewPlate(scene, {
        title: data.title, right: `${data.health}/${data.healthMax}`, ratio: data.health / data.healthMax,
        colors: Pal.health, note: data.trait,
      }),
    ])
  }

  override react(action: ActionId): void {
    if (this.busy) return
    if (action === 'attack') this.strike(this.hero, this.enemy, false)
    if (action === 'defend') this.strike(this.enemy, this.hero, true)
    if (action === 'medkit') this.effect('sparkle', this.hero.x, this.hero.y - 4, 7)
  }

  private strike(attacker: Actor, target: Actor, blocked: boolean): void {
    this.busy = true
    attacker.act('attack')
    this.later(250, () => {
      if (blocked) {
        this.effect('shield', target.x + 10, target.y, 9)
      } else {
        target.act('hurt')
        this.effect('hit', target.x, target.y - Math.min(target.size / 2, 26) + 16)
      }
    })
    this.later(600, () => { this.busy = false })
  }
}
