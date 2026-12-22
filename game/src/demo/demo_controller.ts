/**
 * ТЕСТОВОЕ переключение экранов для части 1. Правил игры здесь нет.
 *
 * Кнопки ведут туда же, куда поведут в игре. Кроме того, экраны листаются
 * стрелками влево/вправо или касанием левого/правого края картинки.
 */
import Phaser from 'phaser'
import { overflows } from '../core/brush'
import { VIEW_HEIGHT, WIDTH, type GameScene } from '../game_scene'
import type { ActionId } from '../ui/button_sets'
import type { LogEntry } from '../ui/log_panel'
import { DetectorView } from '../views/detector_view'
import { ORDER, SCREENS, STATS, type ScreenId } from './demo_screens'
import { GalleryView } from './gallery_view'

/** По этому кругу «Исследовать» показывает события. */
const EVENTS: ScreenId[] = [
  'kolyuchnik', 'fire', 'detector', 'marauder', 'electric', 'topyanik', 'gravity', 'deserter', 'acid', 'molchun',
]
const PLACES: ScreenId[] = ['forest', 'village', 'factory', 'swamp']
const LISTS: ScreenId[] = ['trade', 'inventory', 'talk', 'gallery']
const EDGE = 60
const SLOTS = 7
const ARTIFACT_SLOT = 4

/** Что написать в уведомлениях после действия. */
const REPLIES: Partial<Record<ActionId, LogEntry>> = {
  attack: { text: 'Выстрел попал в цель.', change: 'Враг −12', tone: 'good' },
  defend: { text: 'Вы закрылись, удар почти не прошёл.', change: 'Здоровье −2', tone: 'warn' },
  medkit: { text: 'Вы перевязали рану.', change: 'Здоровье +35', tone: 'good' },
  bolt: { text: 'Болт отклонился влево. Справа безопасно.', change: 'Болты −1', tone: 'warn' },
  bypass: { text: 'Вы обошли аномалию стороной.', change: 'Выносливость −15', tone: 'bad' },
  risk: { text: 'Вас задело.', change: 'Здоровье −18', tone: 'bad' },
  take: { text: 'Вы сжали пустоту: артефакт не здесь.' },
  rest: { text: 'Вы выспались в вагоне.', change: 'Выносливость +40', tone: 'good' },
}

export class DemoController {
  readonly order = ORDER
  readonly overflows = overflows
  current: ScreenId = 'base'
  private event = 0
  private place: ScreenId = 'forest'
  private back: ScreenId = 'base'
  private slot = 0
  private moves = 0

  constructor(readonly scene: GameScene) {
    scene.onAction = (id) => this.act(id)
    scene.input.keyboard?.on('keydown-RIGHT', () => this.step(1))
    scene.input.keyboard?.on('keydown-LEFT', () => this.step(-1))
    scene.input.on(Phaser.Input.Events.POINTER_DOWN, (pointer: Phaser.Input.Pointer) => {
      if (pointer.y >= VIEW_HEIGHT) return
      if (pointer.x < EDGE) this.step(-1)
      if (pointer.x > WIDTH - EDGE) this.step(1)
    })
    // Через это имя экраны открывает tests/screens.mjs.
    Object.assign(window, { demo: this })
    this.open('base')
    scene.journal.write({ text: 'Тест: стрелки или край картинки меняют экран.' })
  }

  open(id: ScreenId): void {
    this.current = id
    if (!LISTS.includes(id)) this.back = id
    if (PLACES.includes(id)) this.place = id
    if (id === 'gallery') {
      this.scene.stats.setStats(STATS)
      this.scene.showView(new GalleryView(this.scene), 'list', { select: 'Это тестовый экран, выбирать нечего.' })
      this.scene.journal.reset([
        { text: 'Тестовый экран: все анимации персонажа.' },
        { text: 'Листайте кнопками «Назад» и «Вперёд».' },
      ])
      return
    }
    const screen = SCREENS[id]
    if (screen.state === 'detector') {
      this.slot = screen.data.slot
      this.moves = screen.data.moves
    }
    this.scene.stats.setStats({ ...STATS, ...screen.stats })
    this.scene.showState(screen.state, screen.data, screen.blocked)
    this.scene.journal.reset(screen.log)
  }

  step(delta: number): void {
    this.open(ORDER[(ORDER.indexOf(this.current) + delta + ORDER.length) % ORDER.length])
  }

  private act(id: ActionId): void {
    switch (id) {
      case 'explore': return this.explore()
      case 'detector': case 'inventory': case 'trade': case 'talk': return this.open(id)
      case 'leave': return this.open('base')
      case 'travel': case 'retreat': case 'flee': case 'stow': return this.open(this.place)
      case 'close': return this.open(this.back)
      case 'left': return this.search(-1)
      case 'right': return this.search(1)
    }
    this.scene.view?.react(id)
    const reply = REPLIES[id]
    if (reply) this.scene.journal.write(reply)
  }

  private explore(): void {
    const view = this.scene.view
    view?.react('explore')
    this.scene.time.delayedCall(1000, () => {
      if (this.scene.view !== view) return
      this.open(EVENTS[this.event])
      this.event = (this.event + 1) % EVENTS.length
    })
  }

  /** Сила сигнала для показа: артефакт условно лежит на пятой метке. */
  private search(delta: number): void {
    const target = this.slot + delta
    if (target < 0 || target >= SLOTS) return this.scene.journal.write({ text: 'Дальше не пройти.' })
    this.slot = target
    this.moves = Math.max(0, this.moves - 1)
    if (this.scene.view instanceof DetectorView) {
      this.scene.view.showSearch(target, Math.max(0, 4 - Math.abs(target - ARTIFACT_SLOT)), this.moves)
    }
    this.scene.journal.write({ text: 'Вы прислушались к щелчкам.', change: `Ходов осталось ${this.moves}`, tone: 'warn' })
  }
}
