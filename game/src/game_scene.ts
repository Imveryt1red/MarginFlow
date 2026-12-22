import Phaser from 'phaser'
import { registerTextures } from './core/art.ts'
import { ButtonPanel } from './ui/button_panel.ts'
import type { ActionId, Blocked, ListData, StateName } from './rules/types.ts'
import { buttonsFor } from './ui/button_sets.ts'
import { LogPanel } from './ui/log_panel.ts'
import { StatsPanel } from './ui/stats_panel.ts'
import { AnomalyView, type AnomalyData } from './views/anomaly_view.ts'
import { BaseView } from './views/base_view.ts'
import { CombatView, type CombatData } from './views/combat_view.ts'
import { DetectorView, type DetectorData } from './views/detector_view.ts'
import type { GameView } from './views/game_view.ts'
import { ListView } from './views/list_view.ts'
import { LocationView, type LocationData } from './views/location_view.ts'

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

const VIEWS: { [S in StateName]: new (scene: Phaser.Scene, data: ViewData[S]) => GameView<ViewData[S]> } = {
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
  /** Нажата затемнённая кнопка: почему она недоступна. */
  onDenied: (reason: string) => void = () => {}
  private shown?: StateName

  constructor(private readonly onReady: (scene: GameScene) => void) {
    super('game')
  }

  create(): void {
    registerTextures(this.textures)
    this.stats = this.add.existing(new StatsPanel(this, STATS_Y))
    this.journal = this.add.existing(new LogPanel(this, LOG_Y))
    this.buttons = new ButtonPanel(this, BUTTONS_Y, {
      pressed: (id) => this.onAction(id),
      denied: (reason) => this.onDenied(reason),
    })
    this.onReady(this)
  }

  override update(_time: number, delta: number): void {
    this.view?.tick(delta)
    this.journal.tick(delta)
  }

  /** Обновляет текущий экран, а при смене состояния открывает новый. */
  showState<S extends StateName>(state: S, data: ViewData[S], blocked: Blocked): void {
    if (this.view && this.shown === state) {
      this.view.refresh(data)
    } else {
      this.view?.destroy()
      this.view = this.add.existing(new VIEWS[state](this, data))
      this.children.sendToBack(this.view)
      this.shown = state
    }
    this.buttons.setButtons(buttonsFor(state, blocked))
  }
}
