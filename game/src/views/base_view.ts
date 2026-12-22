import type Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import { Strip } from '../core/strip.ts'
import { GameView } from './game_view.ts'

/** База: полустанок с торговцем, медиком и проводником у костра. */
export class BaseView extends GameView {
  protected override readonly hero: Actor

  constructor(scene: Phaser.Scene) {
    super(scene)
    this.backdrop('base')
    this.hero = new Actor(scene, 88, 208, 'hero')
    this.add([
      new Actor(scene, 38, 198, 'trader'),
      new Actor(scene, 212, 198, 'medic'),
      new Actor(scene, 126, 200, 'guide'),
      new Strip(scene, 158, 208, 'fx/campfire', 7),
      this.hero,
    ])
  }

  refresh(): void {}
}
