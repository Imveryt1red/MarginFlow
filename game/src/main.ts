import Phaser from 'phaser'
import { loadArt } from './core/art.ts'
import { keepWholePixels } from './core/fit.ts'
import { Pal } from './core/pal.ts'
import { GameScene, HEIGHT, WIDTH } from './game_scene.ts'
import { Controller } from './play/controller.ts'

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
  // Через имя zatishye игрой управляет tests/screens.mjs.
  scene: new GameScene((scene) => Object.assign(window, { zatishye: new Controller(scene) })),
})
game.events.once(Phaser.Core.Events.READY, () => keepWholePixels(game))
