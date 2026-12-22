import Phaser from 'phaser'
import { Actor } from '../core/actor.ts'
import { Strip } from '../core/strip.ts'
import type { Tone } from '../rules/types.ts'
import { GameView, GROUND } from './game_view.ts'
import { ViewPlate } from './view_plate.ts'

export interface DetectorData {
  background: string
  /** Сколько меток на земле. */
  slots: number
  /** Где стоит герой. */
  slot: number
  /** Сила сигнала, 0..4. */
  level: number
  /** Сколько ходов осталось. */
  moves: number
}

const FIRST_X = 27
const STEP = 36
/** Период мигания в мс, текст и его тон для уровней 0..4. */
const LEVELS: [number, string, Tone][] = [
  [0, 'Тишина', 'info'],
  [1100, 'Слабый сигнал', 'info'],
  [700, 'Сигнал есть', 'warn'],
  [400, 'Сильный сигнал', 'warn'],
  [200, 'Артефакт под ногами!', 'good'],
]

/** Поиск артефакта: чем он ближе, тем выше уровень и чаще мигание. */
export class DetectorView extends GameView<DetectorData> {
  private readonly markers: Phaser.GameObjects.Image[]
  private readonly device: Phaser.GameObjects.Image
  protected override readonly hero: Actor
  private readonly signal: Strip
  private readonly plate: ViewPlate
  private level = 0
  private time = 0

  constructor(scene: Phaser.Scene, data: DetectorData) {
    super(scene)
    this.backdrop(data.background)
    this.markers = Array.from({ length: data.slots }, (_, i) =>
      new Phaser.GameObjects.Image(scene, FIRST_X + i * STEP, GROUND - 1, 'ui/marker_idle'))
    this.device = new Phaser.GameObjects.Image(scene, 212, 44, 'ui/detector', 0).setOrigin(0)
    this.hero = new Actor(scene, FIRST_X + data.slot * STEP, GROUND, 'hero')
    this.signal = new Strip(scene, 0, GROUND - 32, 'fx/signal', 7)
    this.plate = new ViewPlate(scene, { title: '' })
    this.add([...this.markers, this.device, this.hero, this.signal, this.plate])
    this.refresh(data)
  }

  refresh({ slot, level, moves }: DetectorData): void {
    this.level = level
    this.time = 0
    const x = FIRST_X + slot * STEP
    if (this.hero.x !== x) this.hero.walkTo(x, 300)
    this.markers.forEach((marker, i) => {
      marker.setTexture(`ui/marker_${i !== slot ? 'idle' : level === 4 ? 'hot' : 'here'}`)
    })
    const [, note, tone] = LEVELS[level]
    this.plate.show({ title: 'Поиск артефакта', right: `Ходов: ${moves}`, note, tone })
    this.tick(0)
  }

  override tick(delta: number): void {
    this.time += delta
    const period = LEVELS[this.level][0]
    const lit = this.level > 0 && this.time % period < period * 0.6
    this.device.setFrame(lit ? this.level : 0)
    this.signal.setVisible(lit).setX(this.hero.x + 1)
  }
}
