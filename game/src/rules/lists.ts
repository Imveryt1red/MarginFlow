/** Все списки игры: торговля, рюкзак, дорога, разговоры и встречи. */
import { BALANCE } from '../data/balance.ts'
import type { PersonId } from '../data/ids.ts'
import { DETECTOR, isArtifact, ITEM_IDS, ITEMS } from '../data/items.ts'
import { LOCATION_IDS, LOCATIONS } from '../data/locations.ts'
import { MEETINGS, PEOPLE, PERSON_IDS, QUESTS } from '../data/people.ts'
import type { Game, Rules } from './game.ts'
import { effectsOf, takeOff, useBlocked, useItem } from './gear.ts'
import { isOpen } from './location.ts'
import { attack, choiceBlocked, choose, dealOf, walkAway } from './meeting.ts'
import { pickQuest, questBlocked, questOf } from './quests.ts'
import { signed } from './text.ts'
import { buy, buyBlocked, buyPrice, packName, packSize, sell, sellBlocked, sellPrice } from './trade.ts'
import type { ListData, ListId, ListRow, StateOf } from './types.ts'

/** Строка и то, что случится при выборе. why — почему выбрать нельзя. */
interface Row extends ListRow {
  why?: string
  pick: () => void
}

type List = Omit<ListData, 'rows' | 'selected'> & { rows: Row[]; close: () => void }
type ListState = StateOf<'list'>

export const list: Rules<'list'> = {
  act: {
    prev: (game, state) => step(game, state, -1),
    next: (game, state) => step(game, state, 1),
    select(game, state) {
      openList(game, state).rows[state.index].pick()
      // Проданная или съеденная вещь исчезает из списка: выделение не должно уйти за его край.
      if (game.state === state) state.index = Math.min(state.index, openList(game, state).rows.length - 1)
    },
    close: (game, state) => openList(game, state).close(),
  },
  blocked(game, state) {
    const { why } = openList(game, state).rows[state.index]
    return why ? { select: why } : {}
  },
}

/** Список в том виде, в каком его рисует экран. */
export function listData(game: Game, state: ListState): ListData {
  const { rows, close: _close, ...rest } = openList(game, state)
  return { ...rest, selected: state.index, rows: rows.map(({ why: _why, pick: _pick, ...row }) => row) }
}

const openList = (game: Game, state: ListState): List => LISTS[state.list](game, state)

function step(game: Game, state: ListState, by: number): void {
  const count = openList(game, state).rows.length
  state.index = (state.index + by + count) % count
}

const LISTS: Record<ListId, (game: Game, state: ListState) => List> = {
  buy(game) {
    const { shop } = game.data
    const goods = ITEM_IDS.filter((id) => id in shop.stock)
    return {
      title: 'Лавка Фрола', subtitle: 'Покупка', portrait: 'trader', money: shop.money,
      close: () => game.enter({ name: 'base' }),
      rows: [
        {
          icon: 'btn_trade', name: 'Продать свои вещи', info: 'Фрол берёт вещи за полцены, пока у него есть жетоны.',
          pick: () => game.enter({ name: 'list', list: 'sell', index: ownItems(game).length ? 1 : 0 }),
        },
        ...goods.map((id): Row => ({
          icon: ITEMS[id].icon, name: packName(id), right: String(buyPrice(id)), price: true,
          info: `${ITEMS[id].info} В лавке: ${shop.stock[id]}, у вас: ${owned(game, id)}.`, change: effectsOf(id),
          why: buyBlocked(game, id), pick: () => buy(game, id),
        })),
      ],
    }
  },

  sell(game) {
    return {
      title: 'Лавка Фрола', subtitle: 'Продажа', portrait: 'trader', money: game.data.shop.money,
      close: () => game.enter({ name: 'base' }),
      rows: [
        {
          icon: 'btn_trade', name: 'Вернуться к покупкам', info: 'Посмотреть, что привёз Фрол.',
          pick: () => game.enter({ name: 'list', list: 'buy', index: 1 }),
        },
        ...ownItems(game).map((id): Row => ({
          icon: ITEMS[id].icon, name: packName(id), right: String(sellPrice(id)), price: true,
          info: `${ITEMS[id].info} У вас: ${game.count(id)}.${packSize(id) > 1 ? ' Фрол берёт пачками.' : ''}`,
          change: effectsOf(id), why: sellBlocked(game, id), pick: () => sell(game, id),
        })),
      ],
    }
  },

  bag(game) {
    const { weapon, armor, worn, place } = game.data
    const nothing = () => {}
    return {
      title: 'Инвентарь', subtitle: `Артефакты на поясе: ${worn.length} из ${BALANCE.artifactsWorn}`, portrait: 'hero',
      close: () => game.enter(place ? { name: 'location' } : { name: 'list', list: 'travel', index: LOCATION_IDS.length }),
      rows: [
        { ...itemRow(weapon), right: 'в руках', why: 'Это оружие уже в руках.', pick: nothing },
        { ...itemRow(armor), right: 'надето', why: 'Эта броня уже надета.', pick: nothing },
        ...worn.map((id): Row => ({
          ...itemRow(id), right: 'на поясе', info: `${ITEMS[id].info} Выберите, чтобы снять.`, pick: () => takeOff(game, id),
        })),
        ...ownItems(game).map((id): Row => ({
          ...itemRow(id), right: `×${game.count(id)}`, why: useBlocked(game, id), pick: () => useItem(game, id),
        })),
        { ...DETECTOR, right: 'всегда с вами', why: 'Детектор включают кнопкой, когда есть сигнал.', pick: nothing },
      ],
    }
  },

  travel(game) {
    return {
      title: 'Куда идти', subtitle: 'Дороги от полустанка', portrait: 'guide',
      close: () => game.enter({ name: 'base' }),
      rows: [
        ...LOCATION_IDS.map((id, i): Row => ({
          name: LOCATIONS[id].name, right: isOpen(game, id) ? `${game.data.progress[id]}%` : 'закрыто',
          info: LOCATIONS[id].info,
          why: isOpen(game, id) ? '' : `Сначала разведайте до конца: ${LOCATIONS[LOCATION_IDS[i - 1]].name}.`,
          pick() {
            game.data.place = id
            game.enter({ name: 'location' })
            game.say(LOCATIONS[id].arrive)
          },
        })),
        {
          name: 'Проверить рюкзак', info: 'Надеть броню и артефакты, поесть перед дорогой.',
          pick: () => game.enter({ name: 'list', list: 'bag', index: 0 }),
        },
      ],
    }
  },

  people(game, state) {
    return {
      title: 'Костёр', subtitle: 'С кем поговорить', portrait: PERSON_IDS[state.index],
      close: () => game.enter({ name: 'base' }),
      rows: PERSON_IDS.map((id): Row => ({
        name: `${PEOPLE[id].name}, ${PEOPLE[id].job.toLowerCase()}`, right: questMark(game, id), info: PEOPLE[id].info,
        pick: () => game.enter({ name: 'list', list: 'person', index: 0, person: id }),
      })),
    }
  },

  person(game, state) {
    const id = state.person!
    const person = PEOPLE[id]
    return {
      title: person.name, subtitle: person.job, portrait: id, intro: person.intro,
      close: () => game.enter({ name: 'list', list: 'people', index: PERSON_IDS.indexOf(id) }),
      rows: [
        ...(id === 'medic' ? treatments(game) : []),
        questRow(game, id),
        {
          name: 'Спросить, что слышно', info: `${person.name} охотно делится советами.`,
          pick: () => game.say(game.random.pick(person.rumors)),
        },
      ],
    }
  },

  meeting(game, state) {
    const id = state.meeting!
    const meeting = MEETINGS[id]
    return {
      title: meeting.title, subtitle: meeting.job, portrait: meeting.who, intro: meeting.intro,
      close: () => walkAway(game),
      rows: [
        ...meeting.choices.map((choice): Row => {
          const deal = dealOf(id, choice)
          const price = deal.take?.money
          return {
            name: choice.name, ...(price && { right: String(price), price: true }),
            info: choice.info, why: choiceBlocked(game, deal), pick: () => choose(game, id, choice),
          }
        }),
        { name: 'Напасть', info: 'Начать бой. Добыча достанется победителю.', pick: () => attack(game, id) },
      ],
    }
  },
}

const itemRow = (id: (typeof ITEM_IDS)[number]) =>
  ({ icon: ITEMS[id].icon, name: ITEMS[id].name, info: ITEMS[id].info, change: effectsOf(id) })

const ownItems = (game: Game) => ITEM_IDS.filter((id) => game.count(id) > 0)

/** Сколько таких вещей у героя вместе с надетыми. */
function owned(game: Game, id: (typeof ITEM_IDS)[number]): number {
  const { weapon, armor, worn } = game.data
  return game.count(id) + (weapon === id || armor === id ? 1 : 0) + (isArtifact(id) ? worn.filter((w) => w === id).length : 0)
}

function questMark(game: Game, id: PersonId): string {
  const reason = questBlocked(game, id)
  if (game.data.quests[id].taken) return reason ? 'задание взято' : 'задание готово'
  return reason ? '' : 'есть работа'
}

function questRow(game: Game, id: PersonId): Row {
  const quest = QUESTS[questOf(game, id)]
  const why = questBlocked(game, id)
  const { taken } = game.data.quests[id]
  if (!taken && why) return { name: 'Спросить о работе', info: 'Пока работы нет.', why, pick: () => {} }
  return {
    name: `${taken ? 'Сдать' : 'Взять'}: «${quest.name}»`, right: String(BALANCE.quests[questOf(game, id)]), price: true,
    info: quest.info, why, pick: () => pickQuest(game, id),
  }
}

function treatments(game: Game): Row[] {
  const { data } = game
  const wounds = game.limit('health') - data.health
  const offer = (name: string, info: string, units: number, price: number, healthy: string, treat: () => string): Row => {
    const cost = units * price
    return {
      name, right: String(cost), price: true, info,
      why: units === 0 ? healthy : data.money < cost ? `Не хватает жетонов: нужно ${cost}, есть ${data.money}.` : '',
      pick() {
        game.give('money', -cost)
        game.say(`${treat()}.`, signed('Жетоны', -cost), 'good', 'heal')
      },
    }
  }
  return [
    offer('Залечить раны', `Жетон за единицу здоровья. Не хватает: ${wounds}.`, wounds, BALANCE.medic.health,
      'Вы здоровы, лечить нечего.', () => `Вера обработала раны: ${game.changeText('health', wounds).toLowerCase()}`),
    offer('Вывести радиацию', `Два жетона за единицу. Накопилось: ${data.radiation}.`, data.radiation, BALANCE.medic.radiation,
      'Счётчик молчит: вы чисты.', () => `Вера поставила капельницу: ${game.changeText('radiation', -data.radiation).toLowerCase()}`),
  ]
}
