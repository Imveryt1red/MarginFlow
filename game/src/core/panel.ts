import Phaser from 'phaser'
import { Brush } from './brush.ts'

let count = 0

/** Часть интерфейса, которая рисует себя кистью и перерисовывается только при изменениях. */
export abstract class Panel extends Phaser.GameObjects.Image {
  private readonly surface: Phaser.Textures.CanvasTexture
  private readonly brush: Brush

  constructor(scene: Phaser.Scene, x: number, y: number, width: number, height: number) {
    const surface = scene.textures.createCanvas(`panel-${count++}`, width, height)!
    super(scene, x, y, surface)
    this.surface = surface
    this.brush = new Brush(surface.getContext())
    this.setOrigin(0)
    this.once(Phaser.GameObjects.Events.DESTROY, () => scene.textures.remove(surface))
  }

  redraw(): void {
    this.brush.clear()
    this.paint(this.brush)
    this.surface.refresh()
  }

  protected abstract paint(brush: Brush): void
}
