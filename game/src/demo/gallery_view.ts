import type Phaser from 'phaser'
import { Actor, ANIMS } from '../core/actor'
import type { Brush } from '../core/brush'
import { Pal } from '../core/pal'
import { Panel } from '../core/panel'
import type { ActionId } from '../ui/button_sets'
import { GameView } from '../views/game_view'

const SPOTS = [[48, 116], [135, 116], [222, 116], [92, 206], [178, 206]]
const NAMES = ['покой', 'ходьба', 'атака', 'урон', 'смерть']
const CAST = [
  ['hero', 'герой'], ['marauder', 'мародёр'], ['deserter', 'дезертир'],
  ['kolyuchnik', 'колючник'], ['topyanik', 'топяник'], ['molchun', 'молчун'],
  ['trader', 'торговец Фрол'], ['medic', 'медик Вера'], ['guide', 'проводник Осип'],
]

/** Тестовый экран: все анимации одного персонажа сразу. В игру не войдёт. */
export class GalleryView extends GameView {
  readonly rowCount = CAST.length
  private readonly window: GalleryWindow
  private readonly actors: Actor[]
  private index = 0

  constructor(scene: Phaser.Scene) {
    super(scene)
    this.window = new GalleryWindow(scene)
    this.actors = SPOTS.map(([x, y]) => new Actor(scene, x, y, 'hero'))
    this.add([this.window, ...this.actors])
    this.show()
  }

  override react(action: ActionId): void {
    if (action === 'next') this.index = (this.index + 1) % CAST.length
    if (action === 'prev') this.index = (this.index - 1 + CAST.length) % CAST.length
    this.show()
  }

  private show(): void {
    const [id, name] = CAST[this.index]
    this.actors.forEach((actor, i) => actor.setActor(id).act(ANIMS[i], true))
    this.window.show(name, `${this.index + 1}/${CAST.length}`, this.actors.map((actor) => actor.sprite.frameCount))
  }
}

class GalleryWindow extends Panel {
  private caption = ''
  private number = ''
  private frames: number[] = []

  constructor(scene: Phaser.Scene) {
    super(scene, 0, 0, 270, 240)
  }

  show(name: string, number: string, frames: number[]): void {
    this.caption = name
    this.number = number
    this.frames = frames
    this.redraw()
  }

  protected paint(brush: Brush): void {
    brush.box('window', 0, 0, this.width, this.height)
    brush.text(14, 14, `Анимации: ${this.caption}`, Pal.accent, 200)
    brush.textRight(256, 14, this.number, Pal.textOld)
    SPOTS.forEach(([x, y], i) => {
      brush.rect(x - 34, y - 1, 68, 1, Pal.line)
      brush.textCenter(x, y + 6, `${NAMES[i]}, ${this.frames[i]} к.`, Pal.textSoft, 84)
    })
  }
}
