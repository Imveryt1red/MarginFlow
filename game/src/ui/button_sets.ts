/** Наборы из четырёх кнопок для каждого состояния игры: [действие, подпись, иконка]. */
const SETS = {
  location: [
    ['explore', 'Исследовать', 'btn_explore'],
    ['detector', 'Детектор', 'item_detector'],
    ['inventory', 'Инвентарь', 'btn_inventory'],
    ['leave', 'Уйти', 'btn_leave'],
  ],
  detector: [
    ['left', 'Влево', 'btn_left'],
    ['right', 'Вправо', 'btn_right'],
    ['take', 'Взять', 'btn_take'],
    ['stow', 'Убрать', 'btn_stow'],
  ],
  anomaly: [
    ['bolt', 'Бросить болт', 'item_bolt'],
    ['bypass', 'Обойти', 'btn_bypass'],
    ['risk', 'Рискнуть', 'btn_risk'],
    ['retreat', 'Отступить', 'btn_retreat'],
  ],
  combat: [
    ['attack', 'Атака', 'btn_attack'],
    ['defend', 'Защита', 'btn_defend'],
    ['medkit', 'Аптечка', 'item_medkit'],
    ['flee', 'Бежать', 'btn_flee'],
  ],
  base: [
    ['trade', 'Торговец', 'btn_trade'],
    ['talk', 'Разговор', 'btn_talk'],
    ['rest', 'Отдых', 'btn_rest'],
    ['travel', 'В путь', 'btn_road'],
  ],
  list: [
    ['prev', 'Назад', 'btn_prev'],
    ['next', 'Вперёд', 'btn_next'],
    ['select', 'Выбрать', 'btn_select'],
    ['close', 'Закрыть', 'btn_close'],
  ],
} as const

export type StateName = keyof typeof SETS
export type ActionId = (typeof SETS)[StateName][number][0]
/** Действие -> причина, по которой оно сейчас недоступно. */
export type Blocked = Partial<Record<ActionId, string>>

export interface ButtonInfo {
  id: ActionId
  text: string
  icon: string
  reason: string
}

export function buttonsFor(state: StateName, blocked: Blocked = {}): ButtonInfo[] {
  return SETS[state].map(([id, text, icon]) => ({ id, text, icon, reason: blocked[id] ?? '' }))
}
