/** Связывает правила и экран: нажатие → правила → сохранение → показ. */
import type Phaser from 'phaser'
import { overflows } from '../core/brush.ts'
import type { GameScene } from '../game_scene.ts'
import { Game } from '../rules/game.ts'
import { newGame, pack, unpack } from '../rules/save.ts'
import type { ActionId, Beat, GameData } from '../rules/types.ts'
import { present } from './present.ts'
import { readSave, writeSave } from './storage.ts'

export class Controller {
  game!: Game
  /** Текст, который не поместился: смотрит проверка в браузере. */
  readonly overflows = overflows
  /** Ещё не показанные события последнего нажатия. */
  private queue: Beat[] = []
  private timer?: Phaser.Time.TimerEvent
  private saveFailed = false

  constructor(readonly scene: GameScene) {
    scene.onAction = (id) => this.press(id)
    scene.onDenied = (reason) => {
      if (!this.skip()) scene.journal.write({ text: reason })
    }
    const text = readSave()
    const saved = text === null ? null : unpack(text)
    this.start(saved ?? newGame(Date.now()))
    if (text !== null && !saved) scene.journal.write({ text: 'Сохранение повреждено. Начата новая игра.', tone: 'bad' })
  }

  /** Идёт движение: события последнего нажатия ещё не все показаны. */
  get busy(): boolean {
    return !!this.timer
  }

  start(data: GameData): void {
    this.timer?.remove()
    this.timer = undefined
    this.queue = []
    this.game = new Game(data)
    this.scene.journal.reset(data.log)
    this.scene.view?.destroy()
    this.scene.view = undefined
    this.settle()
    this.save()
  }

  press(id: ActionId): void {
    if (this.skip()) return
    this.queue = this.game.act(id)
    this.save()
    this.next()
  }

  /** Нажатие во время движения сразу показывает его итог. */
  private skip(): boolean {
    if (!this.timer) return false
    this.timer.remove()
    this.timer = undefined
    for (const beat of this.queue) this.showBeat(beat)
    this.queue = []
    this.settle()
    return true
  }

  /** Показывает события по одному и ждёт конца каждого движения. */
  private next(): void {
    this.timer = undefined
    for (let beat = this.queue.shift(); beat; beat = this.queue.shift()) {
      this.showBeat(beat)
      const wait = (beat.fx && this.scene.view?.play(beat.fx)) || 0
      if (wait > 0) {
        this.timer = this.scene.time.delayedCall(wait, () => this.next())
        return
      }
    }
    this.settle()
  }

  private showBeat({ stats, log, foe }: Beat): void {
    this.scene.stats.setStats(stats)
    if (log) this.scene.journal.write(log)
    if (foe !== undefined) this.scene.view?.showFoe(foe)
  }

  /** Всё показано: экран приводится к состоянию игры. */
  private settle(): void {
    const { state } = this.game
    this.scene.stats.setStats(this.game.stats)
    this.scene.showState(state.name, present(this.game, state), this.game.blocked())
  }

  private save(): void {
    const saved = writeSave(pack(this.game.data))
    if (!saved && !this.saveFailed) {
      this.scene.journal.write({ text: 'Браузер не даёт сохранить игру: после закрытия она начнётся заново.', tone: 'bad' })
    }
    this.saveFailed = !saved
  }
}
