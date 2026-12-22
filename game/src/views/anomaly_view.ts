import Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import { Strip } from '../core/strip.ts'
import type { Fx } from '../rules/types.ts'
import { GameView, GROUND } from './game_view.ts'
import { ViewPlate, type PlateInfo } from './view_plate.ts'

export interface AnomalyData {
  background: string
  anomaly: string
  title: string
  kind: string
  note: string
  /** Болт показал безопасный путь. */
  safe: boolean
}

const HERO_X = 62
const ANOMALY_X = 190
const THROW_MS = 650
const WALK_MS = 700

/** Аномалия: герой слева, аномалия справа. Болт летит по дуге. */
export class AnomalyView extends GameView<AnomalyData> {
  protected override readonly hero: Actor
  private readonly bolt: Strip
  private readonly plate: ViewPlate
  private flight?: Phaser.Tweens.Tween

  constructor(scene: Phaser.Scene, data: AnomalyData) {
    super(scene)
    this.backdrop(data.background)
    this.hero = new Actor(scene, HERO_X, GROUND, 'hero')
    this.bolt = new Strip(scene, 0, 0, 'fx/bolt', 12).setVisible(false)
    this.plate = new ViewPlate(scene, plateOf(data))
    this.add([new Strip(scene, ANOMALY_X, GROUND + 4, `anomalies/${data.anomaly}`, 9), this.hero, this.bolt, this.plate])
    this.once(Phaser.GameObjects.Events.DESTROY, () => this.flight?.remove())
  }

  refresh(data: AnomalyData): void {
    this.plate.show(plateOf(data))
  }

  override play(fx: Fx): number {
    if (fx === 'bolt') {
      this.throwBolt()
      return THROW_MS + 150
    }
    if (fx === 'bypass') {
      this.hero.walkTo(HERO_X + 60, WALK_MS)
      return WALK_MS
    }
    return super.play(fx)
  }

  private throwBolt(): void {
    const from = { x: this.hero.x + 10, y: this.hero.y - 16 }
    const to = { x: ANOMALY_X - 18, y: GROUND - 4 }
    const place = (k: number) => this.bolt.setPosition(
      Math.round(from.x + (to.x - from.x) * k),
      Math.round(from.y + (to.y - from.y) * k - Math.sin(k * Math.PI) * 46),
    )
    place(0).setVisible(true)
    this.flight = this.scene.tweens.addCounter({
      from: 0, to: 1, duration: THROW_MS,
      onUpdate: (tween) => { place(tween.getValue() ?? 1) },
      onComplete: () => {
        this.bolt.setVisible(false)
        this.effect('hit', to.x, to.y + 14)
      },
    })
  }
}

const plateOf = ({ title, kind, note, safe }: AnomalyData): PlateInfo =>
  ({ title, right: kind, note, ...(safe && { tone: 'good' as const }) })
