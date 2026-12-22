import Phaser from 'phaser'
import { registerTextures } from './core/art'
import { ButtonPanel } from './ui/button_panel'
import { buttonsFor, type ActionId, type Blocked, type StateName } from './ui/button_sets'
import { LogPanel } from './ui/log_panel'
import { StatsPanel } from './ui/stats_panel'
import { AnomalyView, type AnomalyData } from './views/anomaly_view'
import { BaseView } from './views/base_view'
import { CombatView, type CombatData } from './views/combat_view'
import { DetectorView, type DetectorData } from './views/detector_view'
import type { GameView } from './views/game_view'
import { ListView, type ListData } from './views/list_view'
import { LocationView, type LocationData } from './views/location_view'

export const WIDTH = 270
export const HEIGHT = 480
/** Верхняя половина — игра, ниже характеристики (64), уведомления (72) и кнопки (104). */
export const VIEW_HEIGHT = 240
const STATS_Y = VIEW_HEIGHT
const LOG_Y = STATS_Y + 64
const BUTTONS_Y = LOG_Y + 72

/** Какие данные нужны экрану каждого состояния. */
export interface ViewData {
  location: LocationData
  detector: DetectorData
  anomaly: AnomalyData
  combat: CombatData
  base: Record<string, never>
  list: ListData
}

const VIEWS: { [S in StateName]: new (scene: Phaser.Scene, data: ViewData[S]) => GameView } = {
  location: LocationView,
  detector: DetectorView,
  anomaly: AnomalyView,
  combat: CombatView,
  base: BaseView,
  list: ListView,
}

/** Главная сцена: верхняя картинка и три панели под ней. */
export class GameScene extends Phaser.Scene {
  view?: GameView
  stats!: StatsPanel
  journal!: LogPanel
  buttons!: ButtonPanel
  /** Сюда приходят нажатия доступных кнопок. */
  onAction: (id: ActionId) => void = () => {}

  constructor(private readonly onReady: (scene: GameScene) => void) {
    super('game')
  }

  create(): void {
    registerTextures(this.textures)
    this.stats = this.add.existing(new StatsPanel(this, STATS_Y))
    this.journal = this.add.existing(new LogPanel(this, LOG_Y))
    this.buttons = new ButtonPanel(this, BUTTONS_Y, {
      pressed: (id) => this.onAction(id),
      denied: (reason) => this.journal.write({ text: reason }),
    })
    this.onReady(this)
  }

  override update(_time: number, delta: number): void {
    this.view?.tick(delta)
    this.journal.tick(delta)
  }

  showState<S extends StateName>(state: S, data: ViewData[S], blocked?: Blocked): void {
    this.showView(new VIEWS[state](this, data), state, blocked)
  }

  showView(view: GameView, state: StateName, blocked?: Blocked): void {
    this.view?.destroy()
    this.view = this.add.existing(view)
    this.children.sendToBack(view)
    this.buttons.setButtons(buttonsFor(state, blocked))
  }
}
