/** ТЕСТОВЫЕ ДАННЫЕ для части 1: примеры всех экранов. В части 2 их заменит игровая логика. */
import type { ViewData } from '../game_scene'
import type { Blocked, StateName } from '../ui/button_sets'
import type { LogEntry } from '../ui/log_panel'
import type { Stats } from '../ui/stats_panel'

export const STATS: Stats = { health: 72, stamina: 58, radiation: 14, hunger: 35, money: 1240, ammo: 18, day: 3 }

interface Common {
  log: LogEntry[]
  stats?: Partial<Stats>
  blocked?: Blocked
}

export type DemoScreen = { [S in StateName]: { state: S; data: ViewData[S] } & Common }[StateName]

const screens = {
  base: {
    state: 'base', data: {},
    log: [
      { text: 'Вы вернулись на полустанок «Тихая-1».' },
      { text: 'Вера осмотрела раны.', change: 'Здоровье +20', tone: 'good' },
      { text: 'Фрол машет вам из вагона: привезли патроны.' },
    ],
  },
  forest: {
    state: 'location',
    data: { background: 'forest', title: 'Сонный бор', progress: 35 },
    log: [
      { text: 'Вы вошли в Сонный бор.' },
      { text: 'Под корнями нашлась банка тушёнки.', change: 'Еда +1', tone: 'good' },
      { text: 'Кусты шевельнулись, но никто не вышел.', change: 'Выносливость −10', tone: 'bad' },
    ],
  },
  village: {
    state: 'location',
    data: { background: 'village', title: 'Малые Перегоны', progress: 60 },
    log: [
      { text: 'Калитка скрипит, хотя ветра нет.' },
      { text: 'В подполе лежал ящик патронов.', change: 'Патроны +6', tone: 'good' },
      { text: 'Счётчик затрещал у колодца.', change: 'Радиация +4', tone: 'bad' },
    ],
  },
  factory: {
    state: 'location',
    data: { background: 'factory', title: 'Завод «Резонанс»', progress: 10 },
    log: [
      { text: 'Ворота цеха 9 открыты настежь.' },
      { text: 'Вы обыскали бытовку.', change: 'Жетоны +45', tone: 'good' },
    ],
  },
  swamp: {
    state: 'location',
    data: { background: 'swamp', title: 'Гать', progress: 85 },
    stats: { stamina: 6, hunger: 78, radiation: 41 },
    blocked: { explore: 'Нет сил идти дальше: нужно 10 выносливости, есть 6.' },
    log: [
      { text: 'Доски прогибаются, вода под ними светится.' },
      { text: 'Вы выбились из сил. Поешьте или вернитесь на базу.', change: 'Выносливость −10', tone: 'bad' },
    ],
  },
  detector: {
    state: 'detector',
    data: { background: 'forest', slots: 7, slot: 3, level: 3, moves: 4 },
    log: [
      { text: 'Детектор поймал сигнал артефакта.' },
      { text: 'Шаг вправо: щелчки стали чаще.', change: 'Ходов осталось 4', tone: 'warn' },
    ],
  },
  fire: {
    state: 'anomaly',
    data: {
      background: 'village', anomaly: 'fire', title: 'Горнило', kind: 'Огненная',
      note: 'Воздух дрожит, камни раскалены',
    },
    log: [
      { text: 'Дорогу перекрыла огненная аномалия.' },
      { text: 'Болт расплавился на лету. Проход слева.', change: 'Болты −1', tone: 'warn' },
    ],
  },
  electric: {
    state: 'anomaly',
    data: {
      background: 'factory', anomaly: 'electric', title: 'Трескун', kind: 'Электрическая',
      note: 'Железо вокруг висит в воздухе',
    },
    log: [
      { text: 'Волосы встали дыбом: впереди трескун.' },
      { text: 'Вы обошли его вдоль стены.', change: 'Выносливость −15', tone: 'bad' },
    ],
  },
  gravity: {
    state: 'anomaly',
    data: {
      background: 'forest', anomaly: 'gravity', title: 'Провал', kind: 'Гравитационная',
      note: 'Ветки и камни тянет внутрь',
    },
    stats: { health: 31 },
    log: [
      { text: 'Земля уходит из-под ног, вас тянет к провалу.' },
      { text: 'Вы рискнули и сорвались.', change: 'Здоровье −22', tone: 'bad' },
    ],
  },
  acid: {
    state: 'anomaly',
    data: {
      background: 'swamp', anomaly: 'acid', title: 'Едкий ключ', kind: 'Кислотная',
      note: 'Из земли бьёт кислота',
    },
    blocked: { bolt: 'Болты закончились. Их можно купить у торговца.' },
    log: [
      { text: 'Пахнет уксусом: рядом едкий ключ.' },
      { text: 'Вы рискнули и вытащили находку.', change: 'Стеклянный мох +1', tone: 'good' },
    ],
  },
  kolyuchnik: {
    state: 'combat',
    data: {
      background: 'forest', enemy: 'kolyuchnik', title: 'Колючник', health: 38, healthMax: 60,
      trait: 'Разбегается и бьёт вдвое сильнее', warning: true,
    },
    log: [
      { text: 'Вы попали в бок.', change: 'Колючник −14', tone: 'good' },
      { text: 'Колючник роет землю и готовит таран.', change: 'Защищайтесь!', tone: 'warn' },
    ],
  },
  topyanik: {
    state: 'combat',
    data: {
      background: 'swamp', enemy: 'topyanik', title: 'Топяник', health: 74, healthMax: 90,
      trait: 'Кислота разъедает броню',
    },
    stats: { health: 45, radiation: 38 },
    log: [
      { text: 'Топяник поднялся из воды.' },
      { text: 'Кислота попала на куртку.', change: 'Броня −3', tone: 'bad' },
    ],
  },
  molchun: {
    state: 'combat',
    data: {
      background: 'factory', enemy: 'molchun', title: 'Молчун', health: 140, healthMax: 140,
      trait: 'Рядом с ним глохнешь: сбежать труднее',
    },
    log: [
      { text: 'Звуки пропали. Из цеха вышел молчун.' },
      { text: 'Волна тишины сбила вас с ног.', change: 'Здоровье −9', tone: 'bad' },
    ],
  },
  marauder: {
    state: 'combat',
    data: {
      background: 'village', enemy: 'marauder', title: 'Мародёр', health: 22, healthMax: 45,
      trait: 'При ударе может украсть жетоны',
    },
    stats: { ammo: 0 },
    blocked: { attack: 'Патронов нет. Защищайтесь или бегите.' },
    log: [
      { text: '«Выворачивай карманы, путник!»' },
      { text: 'Мародёр задел вас ломом.', change: 'Жетоны −30', tone: 'bad' },
    ],
  },
  deserter: {
    state: 'combat',
    data: {
      background: 'factory', enemy: 'deserter', title: 'Дезертир', health: 55, healthMax: 70,
      trait: 'Носит броню и метко стреляет',
    },
    stats: { health: 18 },
    blocked: { medkit: 'Аптечек не осталось.' },
    log: [
      { text: 'Пуля отскочила от бронежилета.', change: 'Дезертир −4', tone: 'good' },
      { text: 'Дезертир попал вам в плечо.', change: 'Здоровье −16', tone: 'bad' },
    ],
  },
  trade: {
    state: 'list',
    data: {
      title: 'Лавка Фрола', subtitle: 'Покупка', portrait: 'trader', money: 860, selected: 0,
      rows: [
        { icon: 'item_medkit', name: 'Аптечка', right: '120', price: true,
          info: 'Бинты, жгут и что-то горькое в ампуле.', change: [['Здоровье +35', 'good']] },
        { icon: 'item_food', name: 'Тушёнка', right: '40', price: true,
          info: 'Срок годности стёрт, но банка целая.', change: [['Голод −30', 'good']] },
        { icon: 'item_bolt', name: 'Болты, 5 шт.', right: '15', price: true,
          info: 'Покажут безопасный путь через аномалию.' },
        { icon: 'item_ammo_box', name: 'Патроны, 10 шт.', right: '80', price: true,
          info: 'Подходят к карабину и обрезу.', change: [['Патроны +10', 'good']] },
        { icon: 'item_rifle', name: 'Карабин «Верста»', right: '950', price: true,
          info: 'Бьёт далеко и точно.', change: [['Урон 18', 'good'], ['Точность 80%', 'good']] },
        { icon: 'item_vest', name: 'Бронежилет', right: '700', price: true,
          info: 'Тяжёлый, зато держит пулю.', change: [['Броня +8', 'good'], ['Выносливость −10', 'bad']] },
      ],
    },
    blocked: { select: 'Торговля заработает в части 2.' },
    log: [
      { text: 'Фрол разложил товар на прилавке.' },
      { text: '«Смотри, трогай, но плати вперёд».' },
    ],
  },
  inventory: {
    state: 'list',
    data: {
      title: 'Инвентарь', subtitle: 'Рюкзак и снаряжение', portrait: 'hero', selected: 3,
      rows: [
        { icon: 'item_shotgun', name: 'Обрез', right: 'в руках',
          info: 'Хорош вблизи, вдаль лучше не стрелять.', change: [['Урон 14', 'good'], ['Точность 65%', 'warn']] },
        { icon: 'item_jacket', name: 'Походная куртка', right: 'надета',
          info: 'Плотный брезент, карманы под болты.', change: [['Броня +3', 'good']] },
        { icon: 'item_detector', name: 'Детектор «Сверчок»', right: 'включён',
          info: 'Стрекочет чаще, когда артефакт рядом.' },
        { icon: 'artifact_warm_stone', name: 'Тёплый камень', right: 'надет',
          info: 'Греет даже в ледяной воде.', change: [['Здоровье +20', 'good'], ['Радиация +2', 'bad']] },
        { icon: 'artifact_thunder_tear', name: 'Слеза грома', right: 'надет',
          info: 'Бьёт током, если сжать в кулаке.', change: [['Выносливость +25', 'good'], ['Здоровье −10', 'bad']] },
        { icon: 'artifact_hollow_nut', name: 'Пустой орех', right: '×1',
          info: 'Внутри темнее, чем должно быть.', change: [['Броня +4', 'good'], ['Голод +5', 'bad']] },
        { icon: 'artifact_glass_moss', name: 'Стеклянный мох', right: '×2',
          info: 'Растёт только у кислотных ключей.', change: [['Радиация −3', 'good'], ['Броня −2', 'bad']] },
        { icon: 'artifact_quiet_note', name: 'Тихая нота', right: '×1',
          info: 'Колокольчик, который не звенит.', change: [['Побег +15%', 'good'], ['Точность −5%', 'bad']] },
        { icon: 'artifact_bloodstone', name: 'Кровяник', right: '×1',
          info: 'Пульсирует в такт сердцу хозяина.', change: [['Урон +5', 'good'], ['Здоровье −15', 'bad']] },
        { icon: 'artifact_rusty_heart', name: 'Ржавое сердце', right: '×1',
          info: 'Тикает, хотя механизма внутри нет.', change: [['Броня +6', 'good'], ['Выносливость −15', 'bad']] },
        { icon: 'artifact_wormwood_eye', name: 'Полынный глаз', right: '×1',
          info: 'Зрачок всегда смотрит на аномалию.', change: [['Точность +10%', 'good'], ['Радиация +4', 'bad']] },
        { icon: 'item_medkit', name: 'Аптечка', right: '×2',
          info: 'Бинты, жгут и что-то горькое в ампуле.', change: [['Здоровье +35', 'good']] },
        { icon: 'item_food', name: 'Тушёнка', right: '×3',
          info: 'Срок годности стёрт, но банка целая.', change: [['Голод −30', 'good']] },
        { icon: 'item_bolt', name: 'Болт', right: '×7',
          info: 'Обычный болт с гайкой. Незаменимая вещь.' },
      ],
    },
    blocked: { select: 'Предметы заработают в части 2.' },
    log: [
      { text: 'Вы открыли рюкзак.' },
      { text: 'Надето артефактов: 2 из 2.', tone: 'warn' },
    ],
  },
  talk: {
    state: 'list',
    data: {
      title: 'Осип', subtitle: 'Проводник', portrait: 'guide', selected: 0,
      intro: '«В бору объявился колючник. Кристаллы у него на спине гудят перед разбегом. Услышишь гул — закрывайся».',
      rows: [
        { name: 'Взять задание «Гул в бору»', right: '150', price: true,
          info: 'Убить колючника в Сонном бору и вернуться к Осипу.' },
        { name: 'Спросить про застывшую грозу',
          info: 'Осип ходит под этими молниями уже двенадцать лет.' },
        { name: 'Попрощаться', info: 'Вернуться к костру.' },
      ],
    },
    blocked: { select: 'Разговоры заработают в части 2.' },
    log: [
      { text: 'Осип подбросил веток в костёр.' },
      { text: 'Новое задание ждёт ответа.', change: 'Гул в бору', tone: 'warn' },
    ],
  },
} satisfies Record<string, DemoScreen>

export type ScreenId = keyof typeof screens | 'gallery'

/** Галереи здесь нет: у неё свой экран, см. gallery_view.ts. */
export const SCREENS: Record<Exclude<ScreenId, 'gallery'>, DemoScreen> = screens

/** Порядок переключения экранов. */
export const ORDER: ScreenId[] = [
  'base', 'forest', 'village', 'factory', 'swamp', 'detector',
  'fire', 'electric', 'gravity', 'acid',
  'kolyuchnik', 'topyanik', 'molchun', 'marauder', 'deserter',
  'trade', 'inventory', 'talk', 'gallery',
]
