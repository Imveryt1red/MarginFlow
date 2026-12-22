/** Люди базы, задания и встречи в вылазке. Награды и условия — в balance.ts. */
import type { ArtifactId, EnemyId, LocationId, MeetingId, PersonId, QuestId } from './ids.ts'

export interface Person {
  name: string
  job: string
  info: string
  intro: string
  quests: readonly QuestId[]
  /** Что ответит на расспросы. */
  rumors: readonly string[]
}

export const PEOPLE: Record<PersonId, Person> = {
  medic: {
    name: 'Вера', job: 'Медик', info: 'Лечит раны и выводит радиацию.',
    intro: '«Садись к свету. Показывай, что болит».',
    quests: ['bring_glass_moss'],
    rumors: [
      '«Радиация до пятидесяти терпима. Дальше она ест здоровье на каждом шаге».',
      '«Голодный боец — мёртвый боец. Ешь в пути, банка и сил прибавит».',
      '«Аптечка в бою стоит хода. Лечись, пока враг не замахнулся».',
    ],
  },
  guide: {
    name: 'Осип', job: 'Проводник', info: 'Знает тропы и повадки мутантов.',
    intro: '«Гроза висит, тропы стоят. Куда собрался?»',
    quests: ['kill_kolyuchnik', 'kill_molchun', 'kill_topyanik'],
    rumors: [
      '«Колючник гудит перед разбегом. Закройся — он сам себя оглушит».',
      '«Болт сперва, ноги потом. Он покажет, где земля держит».',
      '«От молчуна не бегай: рядом с ним ноги ватные. Лучше закрывайся и бей».',
      '«Разведаешь место целиком — покажу дорогу к следующему».',
    ],
  },
  trader: {
    name: 'Фрол', job: 'Торговец', info: 'Платит за артефакты. Иногда просит особые.',
    intro: '«Жетоны есть? Нет? Тогда поговорим о работе».',
    quests: ['bring_warm_stone', 'bring_bloodstone', 'bring_rusty_heart'],
    rumors: [
      '«Товар приходит раз в день. Выспись — и заходи снова».',
      '«Детектор стрекочет чаще — значит, ближе. Не хватай, пока не под ногами».',
      '«Беру за полцены. Зато сразу и без вопросов».',
    ],
  },
}

export const PERSON_IDS = Object.keys(PEOPLE) as PersonId[]

export type Quest = { name: string; info: string; done: string; place: LocationId } &
  ({ kill: EnemyId } | { bring: ArtifactId })

export const QUESTS: Record<QuestId, Quest> = {
  kill_kolyuchnik: {
    name: 'Гул в бору', place: 'forest', kill: 'kolyuchnik',
    info: 'Убить колючника и вернуться к Осипу.', done: '«Слышу, что тихо стало. Держи, заработал».',
  },
  kill_molchun: {
    name: 'Немая смена', place: 'factory', kill: 'molchun',
    info: 'Убить молчуна и вернуться к Осипу.', done: '«Цех снова гудит. Значит, справился».',
  },
  kill_topyanik: {
    name: 'Зелёная вода', place: 'swamp', kill: 'topyanik',
    info: 'Убить топяника и вернуться к Осипу.', done: '«По гати теперь хоть детей води. Шучу».',
  },
  bring_warm_stone: {
    name: 'Камень для печки', place: 'forest', bring: 'warm_stone',
    info: 'Принести Фролу тёплый камень.', done: '«Вот это печка будет! Бери жетоны».',
  },
  bring_bloodstone: {
    name: 'Красный товар', place: 'village', bring: 'bloodstone',
    info: 'Принести Фролу кровяник.', done: '«Бьётся, родимый. Покупатель уже ждёт».',
  },
  bring_rusty_heart: {
    name: 'Сердце цеха', place: 'factory', bring: 'rusty_heart',
    info: 'Принести Фролу ржавое сердце.', done: '«Тикает! Поставлю вместо часов».',
  },
  bring_glass_moss: {
    name: 'Лекарство из мха', place: 'swamp', bring: 'glass_moss',
    info: 'Принести Вере стеклянный мох.', done: '«Этого хватит на десять человек. Спасибо».',
  },
}

export interface Choice {
  id: string
  name: string
  info: string
  /** Если всё прошло мирно. */
  good: string
  /** Если дошло до драки. */
  bad?: string
}

export interface Meeting {
  who: EnemyId
  title: string
  job: string
  appears: string
  intro: string
  choices: readonly Choice[]
}

/** Ответ «Напасть» добавляется к каждой встрече сам. */
export const MEETINGS: Record<MeetingId, Meeting> = {
  toll: {
    who: 'marauder', title: 'Хозяин тропы', job: 'Мародёр',
    appears: 'На тропе сидит человек с ломом.',
    intro: '«Дорога платная, путник. Заплати, и я тебя не видел».',
    choices: [
      { id: 'pay', name: 'Заплатить', info: 'Он пропустит без разговоров.', good: '«Вот это по-людски. Проходи».' },
      {
        id: 'persuade', name: 'Договориться', info: 'Может пропустить даром, а может и ударить.',
        good: '«Ладно, языкастый. Иди, пока я добрый».', bad: '«Слишком много болтаешь!»',
      },
    ],
  },
  hungry: {
    who: 'deserter', title: 'Голодный дезертир', job: 'Дезертир',
    appears: 'Из-за укрытия окликнули: «Не стреляй!»',
    intro: '«Третий день без еды. Есть банка? Отдам патроны».',
    choices: [
      { id: 'feed', name: 'Отдать тушёнку', info: 'Он поделится патронами.', good: '«Спасибо. Держи, мне столько ни к чему».' },
      {
        id: 'refuse', name: 'Отказать', info: 'Скорее всего, он просто уйдёт.',
        good: 'Дезертир махнул рукой и ушёл.', bad: '«Тогда сам возьму!»',
      },
    ],
  },
  wounded: {
    who: 'marauder', title: 'Раненый мародёр', job: 'Мародёр',
    appears: 'У дороги стонет человек в чужой куртке.',
    intro: '«Подрали меня... Дай аптечку. Жетоны отдам, все отдам».',
    choices: [
      { id: 'help', name: 'Отдать аптечку', info: 'Он обещал заплатить.', good: '«Живой... Забирай, как договорились».' },
      { id: 'pass', name: 'Пройти мимо', info: 'Он вас не задержит.', good: 'Вы прошли мимо. Стоны затихли за спиной.' },
    ],
  },
}
