import Phaser from 'phaser'
import { Actor } from '../core/actor'
import { Strip } from '../core/strip'
import type { ActionId } from '../ui/button_sets'
import { GameView, GROUND } from './game_view'
import { ViewPlate } from './view_plate'

export interface AnomalyData {
  background: string
  anomaly: string
  title: string
  kind: string
  note: string
}

const HERO_X = 62
const ANOMALY_X = 190

/** Аномалия: герой слева, аномалия справа. Болт летит по дуге. */
export class AnomalyView extends GameView {
  private readonly hero: Actor
  private readonly bolt: Strip
  private flight?: Phaser.Tweens.Tween

  constructor(scene: Phaser.Scene, data: AnomalyData) {
    super(scene)
    this.backdrop(data.background)
    this.hero = new Actor(scene, HERO_X, GROUND, 'hero')
    this.bolt = new Strip(scene, 0, 0, 'fx/bolt', 12).setVisible(false)
    this.add([
      new Strip(scene, ANOMALY_X, GROUND + 4, `anomalies/${data.anomaly}`, 9),
      this.hero, this.bolt,
      new ViewPlate(scene, { title: data.title, right: data.kind, note: data.note }),
    ])
    this.once(Phaser.GameObjects.Events.DESTROY, () => this.flight?.remove())
  }

  override react(action: ActionId): void {
    if (action === 'bolt') this.throwBolt()
    if (action === 'bypass') this.hero.walkTo(this.hero.x < HERO_X + 10 ? HERO_X + 30 : HERO_X, 700)
    if (action === 'risk') {
      this.hero.act('hurt')
      this.effect('hit', this.hero.x, this.hero.y - 2)
    }
  }

  private throwBolt(): void {
    if (this.bolt.visible) return
    const from = { x: this.hero.x + 10, y: this.hero.y - 16 }
    const to = { x: ANOMALY_X - 18, y: GROUND - 4 }
    const place = (k: number) => this.bolt.setPosition(
      Math.round(from.x + (to.x - from.x) * k),
      Math.round(from.y + (to.y - from.y) * k - Math.sin(k * Math.PI) * 46),
    )
    place(0).setVisible(true)
    this.flight = this.scene.tweens.addCounter({
      from: 0, to: 1, duration: 700,
      onUpdate: (tween) => { place(tween.getValue() ?? 1) },
      onComplete: () => {
        this.bolt.setVisible(false)
        this.effect('hit', to.x, to.y + 14)
      },
    })
  }
}
