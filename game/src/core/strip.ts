import Phaser from 'phaser'

/** Анимация из полосы кадров. Точка привязки — середина нижнего края. */
export class Strip extends Phaser.GameObjects.Sprite {
  constructor(scene: Phaser.Scene, x: number, y: number, key: string, fps: number, loop = true) {
    super(scene, x, y, key)
    this.setOrigin(0.5, 1)
    this.show(key, fps, loop)
  }

  /** done вызывается один раз, когда закончится одноразовая анимация. */
  show(key: string, fps: number, loop = true, done?: () => void): this {
    const name = `${key}|${fps}|${loop}`
    if (!this.scene.anims.exists(name)) {
      this.scene.anims.create({
        key: name, frames: this.scene.anims.generateFrameNumbers(key), frameRate: fps, repeat: loop ? -1 : 0,
      })
    }
    this.off(Phaser.Animations.Events.ANIMATION_COMPLETE)
    if (done) this.once(Phaser.Animations.Events.ANIMATION_COMPLETE, done)
    this.play(name)
    return this
  }

  get frameCount(): number {
    return this.anims.getTotalFrames()
  }
}
