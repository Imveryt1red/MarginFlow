import assert from 'node:assert/strict'
import type { EnemyId, LocationId } from '../src/data/ids.ts'
import { Game } from '../src/rules/game.ts'
import { newGame } from '../src/rules/save.ts'
import { ACTIONS, type ActionId, type GameData, type StateOf } from '../src/rules/types.ts'

export const fresh = (changes: Partial<GameData> = {}, seed = 1): Game => new Game({ ...newGame(seed), ...changes })

export const inPlace = (place: LocationId, changes: Partial<GameData> = {}, seed = 1): Game =>
  fresh({ place, state: { name: 'location' }, ...changes }, seed)

export function inCombat(enemy: EnemyId, fight: Partial<StateOf<'combat'>> = {}, changes: Partial<GameData> = {}): Game {
  return inPlace('forest', {
    state: { name: 'combat', enemy, health: 40, strong: false, stunned: 0, corroded: 0, ...fight }, ...changes,
  })
}

/** Подменяет случай: броски идут по списку, последний повторяется. 0 — успех и минимум, 0.999 — провал и максимум. */
export function rolls(game: Game, ...values: number[]): Game {
  game.random.next = () => (values.length > 1 ? values.shift()! : values[0])
  return game
}

export function stateOf<S extends GameData['state']['name']>(game: Game, name: S): StateOf<S> {
  assert.equal(game.state.name, name)
  return game.state as StateOf<S>
}

export const texts = (beats: ReturnType<Game['act']>): string[] =>
  beats.flatMap(({ log }) => (log ? [[log.text, log.change].filter(Boolean).join(' ')] : []))

export function allowed(game: Game): ActionId[] {
  const blocked = game.blocked()
  return ACTIONS[game.state.name].filter((id) => !blocked[id])
}

/** Выбирает в открытом списке строку с таким названием, нажимая только кнопки. */
export function choose(game: Game, rowsOf: () => string[], name: string): void {
  const at = rowsOf().findIndex((row) => row.includes(name))
  assert.notEqual(at, -1, `нет строки «${name}» среди: ${rowsOf().join(', ')}`)
  while (stateOf(game, 'list').index !== at) game.act('next')
  game.act('select')
}
