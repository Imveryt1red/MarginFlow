class_name DemoScreens
extends RefCounted
## ТЕСТОВЫЕ ДАННЫЕ для части 1: примеры всех экранов. В части 2 их заменит игровая логика.

const STATS := {
	"health": 72, "stamina": 58, "radiation": 14, "hunger": 35, "money": 1240, "ammo": 18, "day": 3,
}

## Порядок переключения экранов.
const ORDER: Array[String] = [
	"base", "forest", "village", "factory", "swamp", "detector",
	"fire", "electric", "gravity", "acid",
	"kolyuchnik", "topyanik", "molchun", "marauder", "deserter",
	"trade", "inventory", "talk", "gallery",
]

## log: [текст, изменение, тон]. blocked: кнопка -> причина недоступности.
const SCREENS := {
	"base": {
		"state": "base", "data": {},
		"log": [
			["Вы вернулись на полустанок «Тихая-1».", "", "info"],
			["Вера осмотрела раны.", "Здоровье +20", "good"],
			["Фрол машет вам из вагона: привезли патроны.", "", "info"],
		],
	},
	"forest": {
		"state": "location",
		"data": {"background": "forest", "title": "Сонный бор", "progress": 35},
		"log": [
			["Вы вошли в Сонный бор.", "", "info"],
			["Под корнями нашлась банка тушёнки.", "Еда +1", "good"],
			["Кусты шевельнулись, но никто не вышел.", "Выносливость −10", "bad"],
		],
	},
	"village": {
		"state": "location",
		"data": {"background": "village", "title": "Малые Перегоны", "progress": 60},
		"log": [
			["Калитка скрипит, хотя ветра нет.", "", "info"],
			["В подполе лежал ящик патронов.", "Патроны +6", "good"],
			["Счётчик затрещал у колодца.", "Радиация +4", "bad"],
		],
	},
	"factory": {
		"state": "location",
		"data": {"background": "factory", "title": "Завод «Резонанс»", "progress": 10},
		"log": [
			["Ворота цеха 9 открыты настежь.", "", "info"],
			["Вы обыскали бытовку.", "Жетоны +45", "good"],
		],
	},
	"swamp": {
		"state": "location",
		"data": {"background": "swamp", "title": "Гать", "progress": 85},
		"stats": {"stamina": 6, "hunger": 78, "radiation": 41},
		"blocked": {"explore": "Нет сил идти дальше: нужно 10 выносливости, есть 6."},
		"log": [
			["Доски прогибаются, вода под ними светится.", "", "info"],
			["Вы выбились из сил. Поешьте или вернитесь на базу.", "Выносливость −10", "bad"],
		],
	},
	"detector": {
		"state": "detector",
		"data": {"background": "forest", "slots": 7, "slot": 3, "level": 3, "moves": 4},
		"log": [
			["Детектор поймал сигнал артефакта.", "", "info"],
			["Шаг вправо: щелчки стали чаще.", "Ходов осталось 4", "warn"],
		],
	},
	"fire": {
		"state": "anomaly",
		"data": {
			"background": "village", "anomaly": "fire", "title": "Горнило", "kind": "Огненная",
			"note": "Воздух дрожит, камни раскалены",
		},
		"log": [
			["Дорогу перекрыла огненная аномалия.", "", "info"],
			["Болт расплавился на лету. Проход слева.", "Болты −1", "warn"],
		],
	},
	"electric": {
		"state": "anomaly",
		"data": {
			"background": "factory", "anomaly": "electric", "title": "Трескун", "kind": "Электрическая",
			"note": "Железо вокруг висит в воздухе",
		},
		"log": [
			["Волосы встали дыбом: впереди трескун.", "", "info"],
			["Вы обошли его вдоль стены.", "Выносливость −15", "bad"],
		],
	},
	"gravity": {
		"state": "anomaly",
		"data": {
			"background": "forest", "anomaly": "gravity", "title": "Провал", "kind": "Гравитационная",
			"note": "Ветки и камни тянет внутрь",
		},
		"stats": {"health": 31},
		"log": [
			["Земля уходит из-под ног, вас тянет к провалу.", "", "info"],
			["Вы рискнули и сорвались.", "Здоровье −22", "bad"],
		],
	},
	"acid": {
		"state": "anomaly",
		"data": {
			"background": "swamp", "anomaly": "acid", "title": "Едкий ключ", "kind": "Кислотная",
			"note": "Из земли бьёт кислота",
		},
		"blocked": {"bolt": "Болты закончились. Их можно купить у торговца."},
		"log": [
			["Пахнет уксусом: рядом едкий ключ.", "", "info"],
			["Вы рискнули и вытащили находку.", "Стеклянный мох +1", "good"],
		],
	},
	"kolyuchnik": {
		"state": "combat",
		"data": {
			"background": "forest", "enemy": "kolyuchnik", "title": "Колючник", "health": 38, "health_max": 60,
			"trait": "Разбегается и бьёт вдвое сильнее", "warning": true,
		},
		"log": [
			["Вы попали в бок.", "Колючник −14", "good"],
			["Колючник роет землю и готовит таран.", "Защищайтесь!", "warn"],
		],
	},
	"topyanik": {
		"state": "combat",
		"data": {
			"background": "swamp", "enemy": "topyanik", "title": "Топяник", "health": 74, "health_max": 90,
			"trait": "Кислота разъедает броню",
		},
		"stats": {"health": 45, "radiation": 38},
		"log": [
			["Топяник поднялся из воды.", "", "info"],
			["Кислота попала на куртку.", "Броня −3", "bad"],
		],
	},
	"molchun": {
		"state": "combat",
		"data": {
			"background": "factory", "enemy": "molchun", "title": "Молчун", "health": 140, "health_max": 140,
			"trait": "Рядом с ним глохнешь: сбежать труднее",
		},
		"log": [
			["Звуки пропали. Из цеха вышел молчун.", "", "info"],
			["Волна тишины сбила вас с ног.", "Здоровье −9", "bad"],
		],
	},
	"marauder": {
		"state": "combat",
		"data": {
			"background": "village", "enemy": "marauder", "title": "Мародёр", "health": 22, "health_max": 45,
			"trait": "При ударе может украсть жетоны",
		},
		"stats": {"ammo": 0},
		"blocked": {"attack": "Патронов нет. Защищайтесь или бегите."},
		"log": [
			["«Выворачивай карманы, путник!»", "", "info"],
			["Мародёр задел вас ломом.", "Жетоны −30", "bad"],
		],
	},
	"deserter": {
		"state": "combat",
		"data": {
			"background": "factory", "enemy": "deserter", "title": "Дезертир", "health": 55, "health_max": 70,
			"trait": "Носит броню и метко стреляет",
		},
		"stats": {"health": 18},
		"blocked": {"medkit": "Аптечек не осталось."},
		"log": [
			["Пуля отскочила от бронежилета.", "Дезертир −4", "good"],
			["Дезертир попал вам в плечо.", "Здоровье −16", "bad"],
		],
	},
	"trade": {
		"state": "list",
		"data": {
			"title": "Лавка Фрола", "subtitle": "Покупка", "portrait": "trader", "right": "860", "selected": 0,
			"rows": [
				{"icon": "item_medkit", "name": "Аптечка", "right": "120", "right_icon": "stat_money",
					"info": "Бинты, жгут и что-то горькое в ампуле.", "change": [["Здоровье +35", "good"]]},
				{"icon": "item_food", "name": "Тушёнка", "right": "40", "right_icon": "stat_money",
					"info": "Срок годности стёрт, но банка целая.", "change": [["Голод −30", "good"]]},
				{"icon": "item_bolt", "name": "Болты, 5 шт.", "right": "15", "right_icon": "stat_money",
					"info": "Покажут безопасный путь через аномалию."},
				{"icon": "item_ammo_box", "name": "Патроны, 10 шт.", "right": "80", "right_icon": "stat_money",
					"info": "Подходят к карабину и обрезу.", "change": [["Патроны +10", "good"]]},
				{"icon": "item_rifle", "name": "Карабин «Верста»", "right": "950", "right_icon": "stat_money",
					"info": "Бьёт далеко и точно.", "change": [["Урон 18", "good"], ["Точность 80%", "good"]]},
				{"icon": "item_vest", "name": "Бронежилет", "right": "700", "right_icon": "stat_money",
					"info": "Тяжёлый, зато держит пулю.", "change": [["Броня +8", "good"], ["Выносливость −10", "bad"]]},
			],
		},
		"blocked": {"select": "Торговля заработает в части 2."},
		"log": [
			["Фрол разложил товар на прилавке.", "", "info"],
			["«Смотри, трогай, но плати вперёд».", "", "info"],
		],
	},
	"inventory": {
		"state": "list",
		"data": {
			"title": "Инвентарь", "subtitle": "Рюкзак и снаряжение", "portrait": "hero", "selected": 3,
			"rows": [
				{"icon": "item_shotgun", "name": "Обрез", "right": "в руках",
					"info": "Хорош вблизи, вдаль лучше не стрелять.", "change": [["Урон 14", "good"], ["Точность 65%", "warn"]]},
				{"icon": "item_jacket", "name": "Походная куртка", "right": "надета",
					"info": "Плотный брезент, карманы под болты.", "change": [["Броня +3", "good"]]},
				{"icon": "item_detector", "name": "Детектор «Сверчок»", "right": "включён",
					"info": "Стрекочет чаще, когда артефакт рядом."},
				{"icon": "artifact_warm_stone", "name": "Тёплый камень", "right": "надет",
					"info": "Греет даже в ледяной воде.", "change": [["Здоровье +20", "good"], ["Радиация +2", "bad"]]},
				{"icon": "artifact_thunder_tear", "name": "Слеза грома", "right": "надет",
					"info": "Бьёт током, если сжать в кулаке.", "change": [["Выносливость +25", "good"], ["Здоровье −10", "bad"]]},
				{"icon": "artifact_hollow_nut", "name": "Пустой орех", "right": "×1",
					"info": "Внутри темнее, чем должно быть.", "change": [["Броня +4", "good"], ["Голод +5", "bad"]]},
				{"icon": "artifact_glass_moss", "name": "Стеклянный мох", "right": "×2",
					"info": "Растёт только у кислотных ключей.", "change": [["Радиация −3", "good"], ["Броня −2", "bad"]]},
				{"icon": "artifact_quiet_note", "name": "Тихая нота", "right": "×1",
					"info": "Колокольчик, который не звенит.", "change": [["Побег +15%", "good"], ["Точность −5%", "bad"]]},
				{"icon": "artifact_bloodstone", "name": "Кровяник", "right": "×1",
					"info": "Пульсирует в такт сердцу хозяина.", "change": [["Урон +5", "good"], ["Здоровье −15", "bad"]]},
				{"icon": "artifact_rusty_heart", "name": "Ржавое сердце", "right": "×1",
					"info": "Тикает, хотя механизма внутри нет.", "change": [["Броня +6", "good"], ["Выносливость −15", "bad"]]},
				{"icon": "artifact_wormwood_eye", "name": "Полынный глаз", "right": "×1",
					"info": "Зрачок всегда смотрит на аномалию.", "change": [["Точность +10%", "good"], ["Радиация +4", "bad"]]},
				{"icon": "item_medkit", "name": "Аптечка", "right": "×2",
					"info": "Бинты, жгут и что-то горькое в ампуле.", "change": [["Здоровье +35", "good"]]},
				{"icon": "item_food", "name": "Тушёнка", "right": "×3",
					"info": "Срок годности стёрт, но банка целая.", "change": [["Голод −30", "good"]]},
				{"icon": "item_bolt", "name": "Болт", "right": "×7",
					"info": "Обычный болт с гайкой. Незаменимая вещь."},
			],
		},
		"blocked": {"select": "Предметы заработают в части 2."},
		"log": [
			["Вы открыли рюкзак.", "", "info"],
			["Надето артефактов: 2 из 2.", "", "warn"],
		],
	},
	"talk": {
		"state": "list",
		"data": {
			"title": "Осип", "subtitle": "Проводник", "portrait": "guide", "selected": 0,
			"intro": "«В бору объявился колючник. Кристаллы у него на спине гудят перед разбегом. Услышишь гул — закрывайся».",
			"rows": [
				{"name": "Взять задание «Гул в бору»", "right": "150", "right_icon": "stat_money",
					"info": "Убить колючника в Сонном бору и вернуться к Осипу."},
				{"name": "Спросить про застывшую грозу",
					"info": "Осип ходит под этими молниями уже двенадцать лет."},
				{"name": "Попрощаться", "info": "Вернуться к костру."},
			],
		},
		"blocked": {"select": "Разговоры заработают в части 2."},
		"log": [
			["Осип подбросил веток в костёр.", "", "info"],
			["Новое задание ждёт ответа.", "Гул в бору", "warn"],
		],
	},
	"gallery": {
		"state": "list", "scene": "res://scenes/demo/gallery_view.tscn",
		"data": {
			"cast": [
				["hero", "герой"], ["marauder", "мародёр"], ["deserter", "дезертир"],
				["kolyuchnik", "колючник"], ["topyanik", "топяник"], ["molchun", "молчун"],
				["trader", "торговец Фрол"], ["medic", "медик Вера"], ["guide", "проводник Осип"],
			],
		},
		"blocked": {"select": "Это тестовый экран, выбирать нечего."},
		"log": [
			["Тестовый экран: все анимации персонажа.", "", "info"],
			["Листайте кнопками «Назад» и «Вперёд».", "", "info"],
		],
	},
}
