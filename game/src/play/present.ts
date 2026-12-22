/** Что показать на экране для текущего состояния игры. */
import { ANOMALIES } from '../data/anomalies.ts'
import { BALANCE } from '../data/balance.ts'
import { ENEMIES } from '../data/enemies.ts'
import { LOCATIONS } from '../data/locations.ts'
import type { ViewData } from '../game_scene.ts'
import { signalLevel, signalOf } from '../rules/detector.ts'
import type { Game } from '../rules/game.ts'
import { listData } from '../rules/lists.ts'
import { placeOf } from '../rules/location.ts'
import type { StateName, StateOf } from '../rules/types.ts'

const SCREENS: { [S in StateName]: (game: Game, state: StateOf<S>) => ViewData[S] } = {
  base: () => ({}),
  location(game) {
    const { name, background } = LOCATIONS[placeOf(game)]
    return { background, title: name, progress: game.data.progress[placeOf(game)] }
  },
  detector(game) {
    const signal = signalOf(game)
    return {
      background: backgroundOf(game), slots: BALANCE.detector.slots,
      slot: signal.slot, level: signalLevel(signal), moves: signal.moves,
    }
  },
  anomaly(game, { anomaly, mapped }) {
    const { name, kind, note, path } = ANOMALIES[anomaly]
    return { background: backgroundOf(game), anomaly, title: name, kind, note: mapped ? path : note, safe: mapped }
  },
  combat(game, { enemy, health, strong }) {
    const { name, traitInfo } = ENEMIES[enemy]
    return {
      background: backgroundOf(game), enemy, title: name, health, healthMax: BALANCE.enemies[enemy].health,
      trait: traitInfo, warning: strong,
    }
  },
  list: (game, state) => listData(game, state),
}

const backgroundOf = (game: Game) => LOCATIONS[placeOf(game)].background

export function present<S extends StateName>(game: Game, state: StateOf<S>): ViewData[S] {
  return SCREENS[state.name as S](game, state)
}
