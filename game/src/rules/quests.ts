/** Задания: убить мутанта или принести артефакт. У каждого человека одно за раз, по кругу. */
import { BALANCE } from '../data/balance.ts'
import type { EnemyId, PersonId, QuestId } from '../data/ids.ts'
import { ITEMS } from '../data/items.ts'
import { LOCATIONS } from '../data/locations.ts'
import { PEOPLE, PERSON_IDS, QUESTS } from '../data/people.ts'
import type { Game } from './game.ts'
import { isOpen } from './location.ts'
import { signed } from './text.ts'

export function questOf(game: Game, person: PersonId): QuestId {
  const { quests } = PEOPLE[person]
  return quests[game.data.quests[person].index % quests.length]
}

/** Почему задание пока нельзя взять или сдать. Пусто — можно. */
export function questBlocked(game: Game, person: PersonId): string {
  const quest = QUESTS[questOf(game, person)]
  const progress = game.data.quests[person]
  if (!progress.taken) {
    return isOpen(game, quest.place) ? '' : `Сначала откройте дорогу: ${LOCATIONS[quest.place].name}.`
  }
  if ('kill' in quest) return progress.killed ? '' : 'Задание ещё не выполнено.'
  if (game.count(quest.bring) > 0) return ''
  return game.data.worn.includes(quest.bring) ? 'Сначала снимите артефакт с пояса.' : `Нужен предмет: ${ITEMS[quest.bring].name}.`
}

/** Взять задание, а если оно выполнено — сдать и получить награду. */
export function pickQuest(game: Game, person: PersonId): void {
  const id = questOf(game, person)
  const quest = QUESTS[id]
  const progress = game.data.quests[person]
  if (!progress.taken) {
    progress.taken = true
    game.say(`Новое задание: ${quest.info}`, `«${quest.name}»`, 'warn')
    return
  }
  if ('bring' in quest) game.give(quest.bring, -1)
  game.give('money', BALANCE.quests[id])
  game.data.quests[person] = { index: (progress.index + 1) % PEOPLE[person].quests.length, taken: false, killed: false }
  game.say(quest.done, signed('Жетоны', BALANCE.quests[id]), 'good')
}

export function noteKill(game: Game, enemy: EnemyId): void {
  for (const person of PERSON_IDS) {
    const progress = game.data.quests[person]
    const quest = QUESTS[questOf(game, person)]
    if (!progress.taken || progress.killed || !('kill' in quest) || quest.kill !== enemy) continue
    progress.killed = true
    game.say(`Задание «${quest.name}» выполнено.`, `Вернитесь: ${PEOPLE[person].name}`, 'good')
  }
}
