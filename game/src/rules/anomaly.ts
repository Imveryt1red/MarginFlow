/** Аномалия: болт, обход, риск или отступление. */
import { BALANCE, type Range } from '../data/balance.ts'
import type { ArtifactId } from '../data/ids.ts'
import { ANOMALIES } from '../data/anomalies.ts'
import { ITEMS } from '../data/items.ts'
import { die } from './death.ts'
import type { Game, Rules } from './game.ts'
import { advance, placeOf } from './location.ts'
import type { StateOf } from './types.ts'

export const bypassCost = (state: StateOf<'anomaly'>): number =>
  state.mapped ? BALANCE.anomaly.bypassSafe : BALANCE.anomaly.bypass

export const riskChance = (state: StateOf<'anomaly'>): number =>
  state.mapped ? BALANCE.anomaly.riskSafe : BALANCE.anomaly.risk

export const anomaly: Rules<'anomaly'> = {
  act: {
    bolt(game, state) {
      game.give('bolt', -1)
      state.mapped = true
      game.say(ANOMALIES[state.anomaly].bolt, 'Болты −1', 'warn', 'bolt')
    },
    bypass(game, state) {
      const cost = game.changeText('stamina', -bypassCost(state))
      game.say(state.mapped ? 'Вы прошли по безопасному пути.' : 'Вы сделали большой крюк.', cost, 'bad', 'bypass')
      game.enter({ name: 'location' })
      advance(game)
    },
    risk,
    retreat(game) {
      game.enter({ name: 'location' })
      game.say('Вы отступили. Разведка не продвинулась.')
    },
  },
  blocked(game, state) {
    const cost = bypassCost(state)
    return {
      ...(state.mapped ? { bolt: 'Безопасный путь уже виден.' }
        : game.count('bolt') === 0 && { bolt: 'Болты закончились. Их продаёт Фрол.' }),
      ...(game.data.stamina < cost && { bypass: `Для обхода нужно ${cost} выносливости, есть ${game.data.stamina}.` }),
    }
  },
}

function risk(game: Game, state: StateOf<'anomaly'>): void {
  const rules = BALANCE.anomaly
  if (game.random.chance(riskChance(state))) {
    let found: string
    if (game.random.chance(rules.artifact)) {
      const id = game.random.weighted<ArtifactId>(BALANCE.locations[placeOf(game)].artifacts)
      game.give(id, 1)
      found = `${ITEMS[id].name} +1`
    } else {
      found = game.loot(rules.loot)
    }
    game.say('Вы проскочили и прихватили добычу.', found, 'good', 'find')
  } else {
    const harm = rules.harm[state.anomaly]
    const roll = (range?: Range) => (range ? game.random.between(range) : 0)
    const changes = [
      game.changeText('health', -roll(harm.health)),
      game.changeText('stamina', -roll(harm.stamina)),
      game.changeText('radiation', roll(harm.radiation)),
    ]
    game.say(ANOMALIES[state.anomaly].harm, changes.filter(Boolean).join(', '), 'bad', 'hurt')
    if (game.data.health <= 0) return die(game)
  }
  game.enter({ name: 'location' })
  advance(game)
}
