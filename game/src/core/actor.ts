import Phaser from 'phaser'
import { hasImage, image } from './art.ts'
import { Strip } from './strip.ts'

export const ANIMS = ['idle', 'walk', 'attack', 'hurt', 'death'] as const
export type AnimName = (typeof ANIMS)[number]
const FPS: Record<AnimName, number> = { idle: 4, walk: 9, attack: 7, hurt: 8, death: 6 }

/** Человек или мутант с тенью под ногами. Координаты — точка между ступнями. */
export class Actor extends Phaser.GameObjects.Container {
  readonly sprite: Strip
  private readonly shadow: Phaser.GameObjects.Image
  private folder = ''
  private walking?: Phaser.Tweens.Tween

  constructor(scene: Phaser.Scene, x: number, y: number, private actorId: string) {
    super(scene, x, y)
    this.findFolder()
    this.shadow = new Phaser.GameObjects.Image(scene, 0, 0, 'fx/shadow_small').setOrigin(0)
    this.sprite = new Strip(scene, 0, 0, this.key('idle'), FPS.idle)
    this.add([this.shadow, this.sprite])
    this.placeShadow()
    this.once(Phaser.GameObjects.Events.DESTROY, () => this.walking?.remove())
  }

  setActor(id: string): this {
    this.actorId = id
    this.findFolder()
    this.placeShadow()
    return this.act('idle')
  }

  /** Одноразовые анимации потом переходят в покой, смерть замирает на последнем кадре. */
  act(name: AnimName, loop = name === 'idle' || name === 'walk'): this {
    const then = loop || name === 'death' ? undefined : () => this.act('idle')
    this.sprite.show(this.key(name), FPS[name], loop, then)
    return this
  }

  /** Перемещение целыми пикселями, чтобы спрайт не дрожал. */
  walkTo(x: number, ms: number): void {
    this.walking?.remove()
    this.act('walk')
    this.walking = this.scene.tweens.addCounter({
      from: this.x, to: x, duration: ms,
      onUpdate: (tween) => { this.x = Math.round(tween.getValue() ?? x) },
      onComplete: () => { this.x = x; this.act('idle') },
    })
  }

  /** Рост кадра в пикселях. */
  get size(): number {
    return this.sprite.height
  }

  private key(name: AnimName): string {
    return `${this.folder}/${this.actorId}_${name}`
  }

  private findFolder(): void {
    this.folder = ['characters', 'mutants'].find((folder) => hasImage(`${folder}/${this.actorId}_idle`)) ?? ''
    if (!this.folder) throw new Error(`Нет персонажа ${this.actorId}`)
  }

  private placeShadow(): void {
    const texture = image(this.key('idle')).height <= 32 ? 'fx/shadow_small' : 'fx/shadow_big'
    this.shadow.setTexture(texture)
    this.shadow.setPosition(-this.shadow.width / 2, -1 - Math.floor(this.shadow.height / 2))
  }
}
