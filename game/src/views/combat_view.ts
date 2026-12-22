import Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import { Pal } from '../core/pal.ts'
import type { Fx } from '../rules/types.ts'
import { GameView, GROUND } from './game_view.ts'
import { ViewPlate } from './view_plate.ts'

export interface CombatData {
  background: string
  enemy: string
  title: string
  health: number
  healthMax: number
  /** Особенность врага. */
  trait: string
  /** Враг готовит сильный удар. */
  warning: boolean
}

const HERO_X = 74
const ENEMY_X = 190
const BLOW_MS = 600

/** Бой: герой слева, враг справа, табличка врага сверху. */
export class CombatView extends GameView<CombatData> {
  protected override readonly hero: Actor
  private readonly enemy: Actor
  private readonly alert: Phaser.GameObjects.Image
  private readonly plate: ViewPlate

  constructor(scene: Phaser.Scene, private info: CombatData) {
    super(scene)
    this.backdrop(info.background)
    this.enemy = new Actor(scene, ENEMY_X, GROUND, info.enemy)
    this.hero = new Actor(scene, HERO_X, GROUND, 'hero')
    this.alert = new Phaser.GameObjects.Image(scene, ENEMY_X - 8, GROUND - this.enemy.size - 18, 'icons/btn_alert').setOrigin(0)
    this.plate = new ViewPlate(scene, { title: '' })
    this.add([this.enemy, this.hero, this.alert, this.plate])
    this.refresh(info)
  }

  refresh(info: CombatData): void {
    this.info = info
    this.alert.setVisible(info.warning)
    this.showFoe(info.health)
  }

  override showFoe(health: number): void {
    const { title, healthMax, trait } = this.info
    this.plate.show({ title, right: `${health}/${healthMax}`, ratio: health / healthMax, colors: Pal.health, note: trait })
  }

  override play(fx: Fx): number {
    switch (fx) {
      case 'hit': return this.blow(this.hero, this.enemy, 'hurt')
      case 'miss': return this.blow(this.hero, this.enemy)
      case 'enemy_hits': return this.blow(this.enemy, this.hero, 'hurt')
      case 'enemy_blocked': return this.blow(this.enemy, this.hero, 'shield')
      case 'enemy_misses': return this.blow(this.enemy, this.hero)
      case 'guard':
        this.effect('shield', this.hero.x + 10, this.hero.y, 9)
        return 300
      case 'enemy_dies':
        this.alert.setVisible(false)
        this.enemy.act('death')
        return 1000
      default: return super.play(fx)
    }
  }

  /** Замах, а через миг его итог: рана, щит или промах. */
  private blow(attacker: Actor, target: Actor, result?: 'hurt' | 'shield'): number {
    attacker.act('attack')
    this.later(220, () => {
      if (result === 'shield') this.effect('shield', target.x + 10, target.y, 9)
      if (result !== 'hurt') return
      target.act('hurt')
      this.effect('hit', target.x, target.y - Math.min(target.size / 2, 26) + 16)
    })
    return BLOW_MS
  }
}
