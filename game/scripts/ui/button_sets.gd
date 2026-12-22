class_name ButtonSets
extends RefCounted
## Наборы из четырёх кнопок для каждого состояния игры.

const SETS := {
	"location": [
		{"id": "explore", "text": "Исследовать", "icon": "btn_explore"},
		{"id": "detector", "text": "Детектор", "icon": "item_detector"},
		{"id": "inventory", "text": "Инвентарь", "icon": "btn_inventory"},
		{"id": "leave", "text": "Уйти", "icon": "btn_leave"},
	],
	"detector": [
		{"id": "left", "text": "Влево", "icon": "btn_left"},
		{"id": "right", "text": "Вправо", "icon": "btn_right"},
		{"id": "take", "text": "Взять", "icon": "btn_take"},
		{"id": "stow", "text": "Убрать", "icon": "btn_stow"},
	],
	"anomaly": [
		{"id": "bolt", "text": "Бросить болт", "icon": "item_bolt"},
		{"id": "bypass", "text": "Обойти", "icon": "btn_bypass"},
		{"id": "risk", "text": "Рискнуть", "icon": "btn_risk"},
		{"id": "retreat", "text": "Отступить", "icon": "btn_retreat"},
	],
	"combat": [
		{"id": "attack", "text": "Атака", "icon": "btn_attack"},
		{"id": "defend", "text": "Защита", "icon": "btn_defend"},
		{"id": "medkit", "text": "Аптечка", "icon": "item_medkit"},
		{"id": "flee", "text": "Бежать", "icon": "btn_flee"},
	],
	"base": [
		{"id": "trade", "text": "Торговец", "icon": "btn_trade"},
		{"id": "talk", "text": "Разговор", "icon": "btn_talk"},
		{"id": "rest", "text": "Отдых", "icon": "btn_rest"},
		{"id": "travel", "text": "В путь", "icon": "btn_road"},
	],
	"list": [
		{"id": "prev", "text": "Назад", "icon": "btn_prev"},
		{"id": "next", "text": "Вперёд", "icon": "btn_next"},
		{"id": "select", "text": "Выбрать", "icon": "btn_select"},
		{"id": "close", "text": "Закрыть", "icon": "btn_close"},
	],
}


## Кнопки состояния. blocked: id кнопки -> причина, по которой она недоступна.
static func build(state: String, blocked: Dictionary = {}) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for item: Dictionary in SETS[state]:
		var copy := item.duplicate()
		copy["reason"] = blocked.get(item["id"], "")
		out.append(copy)
	return out
