/** Подписи и иконки кнопок. Какие кнопки есть в каждом состоянии, решают правила: rules/types.ts. */
import { ACTIONS, type ActionId, type Blocked, type StateName } from '../rules/types.ts'

const LABELS: Record<ActionId, [text: string, icon: string]> = {
  explore: ['Исследовать', 'btn_explore'],
  detector: ['Детектор', 'item_detector'],
  inventory: ['Инвентарь', 'btn_inventory'],
  leave: ['Уйти', 'btn_leave'],
  left: ['Влево', 'btn_left'],
  right: ['Вправо', 'btn_right'],
  take: ['Взять', 'btn_take'],
  stow: ['Убрать', 'btn_stow'],
  bolt: ['Бросить болт', 'item_bolt'],
  bypass: ['Обойти', 'btn_bypass'],
  risk: ['Рискнуть', 'btn_risk'],
  retreat: ['Отступить', 'btn_retreat'],
  attack: ['Атака', 'btn_attack'],
  defend: ['Защита', 'btn_defend'],
  medkit: ['Аптечка', 'item_medkit'],
  flee: ['Бежать', 'btn_flee'],
  trade: ['Торговец', 'btn_trade'],
  talk: ['Разговор', 'btn_talk'],
  rest: ['Отдых', 'btn_rest'],
  travel: ['В путь', 'btn_road'],
  prev: ['Назад', 'btn_prev'],
  next: ['Вперёд', 'btn_next'],
  select: ['Выбрать', 'btn_select'],
  close: ['Закрыть', 'btn_close'],
}

export interface ButtonInfo {
  id: ActionId
  text: string
  icon: string
  /** Почему кнопка недоступна. Пусто — доступна. */
  reason: string
}

export const buttonsFor = (state: StateName, blocked: Blocked): ButtonInfo[] =>
  ACTIONS[state].map((id) => ({ id, text: LABELS[id][0], icon: LABELS[id][1], reason: blocked[id] ?? '' }))
