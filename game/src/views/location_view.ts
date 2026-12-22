import type Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import type { Fx } from '../rules/types.ts'
import { GameView, GROUND } from './game_view.ts'
import { ViewPlate, type PlateInfo } from './view_plate.ts'

export interface LocationData {
  background: string
  title: string
  /** Разведанность, 0..100. */
  progress: number
}

const LEFT = 78
const RIGHT = 200
const STEP = 44
const WALK_MS = 650

/** Локация: фон, герой и табличка с названием и разведанностью. */
export class LocationView extends GameView<LocationData> {
  protected override readonly hero: Actor
  private readonly plate: ViewPlate

  constructor(scene: Phaser.Scene, data: LocationData) {
    super(scene)
    this.backdrop(data.background)
    this.hero = new Actor(scene, LEFT, GROUND, 'hero')
    this.plate = new ViewPlate(scene, plateOf(data))
    this.add([this.hero, this.plate])
  }

  refresh(data: LocationData): void {
    this.plate.show(plateOf(data))
  }

  override play(fx: Fx): number {
    if (fx !== 'walk') return super.play(fx)
    let target = this.hero.x + STEP
    if (target > RIGHT) {
      this.hero.x = LEFT - STEP
      target = LEFT
    }
    this.hero.walkTo(target, WALK_MS)
    return WALK_MS
  }
}

const plateOf = ({ title, progress }: LocationData): PlateInfo =>
  ({ title, right: `Разведано ${progress}%`, ratio: progress / 100 })
