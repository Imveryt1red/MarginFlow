import type Phaser from 'phaser'
import { Actor } from '../core/actor'
import type { ActionId } from '../ui/button_sets'
import { GameView, GROUND } from './game_view'
import { ViewPlate } from './view_plate'

export interface LocationData {
  background: string
  title: string
  /** Разведанность, 0..100. */
  progress: number
}

const LEFT = 78
const RIGHT = 200

/** Локация: фон, герой и табличка с названием и разведанностью. */
export class LocationView extends GameView {
  private readonly hero: Actor

  constructor(scene: Phaser.Scene, data: LocationData) {
    super(scene)
    this.backdrop(data.background)
    this.hero = new Actor(scene, LEFT, GROUND, 'hero')
    this.add([this.hero, new ViewPlate(scene, {
      title: data.title, right: `Разведано ${data.progress}%`, ratio: data.progress / 100,
    })])
  }

  override react(action: ActionId): void {
    if (action !== 'explore') return
    let target = this.hero.x + 44
    if (target > RIGHT) {
      this.hero.x = LEFT - 40
      target = LEFT
    }
    this.hero.walkTo(target, 900)
  }
}
