import type Phaser from 'phaser'
import { Actor } from '../core/actor'
import { Strip } from '../core/strip'
import { GameView } from './game_view'

/** База: полустанок с торговцем, медиком и проводником у костра. */
export class BaseView extends GameView {
  constructor(scene: Phaser.Scene) {
    super(scene)
    this.backdrop('base')
    this.add([
      new Actor(scene, 38, 198, 'trader'),
      new Actor(scene, 212, 198, 'medic'),
      new Actor(scene, 126, 200, 'guide'),
      new Strip(scene, 158, 208, 'fx/campfire', 7),
      new Actor(scene, 88, 208, 'hero'),
    ])
  }
}
