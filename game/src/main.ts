import Phaser from 'phaser'
import { loadArt } from './core/art'
import { keepWholePixels } from './core/fit'
import { Pal } from './core/pal'
import { DemoController } from './demo/demo_controller'
import { GameScene, HEIGHT, WIDTH } from './game_scene'

await loadArt()

const game = new Phaser.Game({
  parent: 'game',
  width: WIDTH,
  height: HEIGHT,
  backgroundColor: Pal.back,
  pixelArt: true,
  scale: { mode: Phaser.Scale.NONE, autoCenter: Phaser.Scale.NO_CENTER },
  input: { activePointers: 2 },
  audio: { noAudio: true },
  disableContextMenu: true,
  banner: false,
  scene: new GameScene((scene) => new DemoController(scene)),
})
game.events.once(Phaser.Core.Events.READY, () => keepWholePixels(game))
