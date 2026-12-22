# Mercedes-AMG G 63, 3D-модель

Неофициальная фанатская модель. Вся геометрия строится кодом на Python в Blender, готовых чужих мешей и фотографий в ней нет. Звуки настоящие: это записи машин, список авторов ниже.

| Файл | Что внутри |
| --- | --- |
| `g63.glb` | готовая модель с дисками 22″ для любого просмотрщика, three.js, Unity (через glTFast), Unreal |
| `g63.blend` | сцена Blender с двумя комплектами дисков (20″ скрыты) |
| `renders/` | картинки из Cycles |
| `viewer/` | веб-страница: цвет кузова и кожи, диски, двери, свет, двигатель, поворотники и поездка |
| `viewer/snd/` | звуки в MP3, вырезанные из записей |
| `src/` | исходный код модели |

## Устройство модели

Единицы в файлах: метры. Перед машины смотрит в −Y в Blender и в +Z в glTF.

Подвижные части висят на пустышках с правильными осями:

- `door_FL`, `door_RL`: открываются поворотом до −68° вокруг вертикали, `door_FR`, `door_RR`: до +68°
- `tailgate`: до −95°, запаска едет вместе с дверью
- `steering`: руль
- `hub_FL` и другие: поворот колеса, внутри `spin_FL`: качение, `brake_FL`: диск и суппорт, которые не вращаются

Материалы названы по назначению: `paint` (кузов), `leather` и `leather2` (кожа), `rim_dark`, `rim_lip` (диски), `led_white`, `led_red`, `led_amber` (свет). Чтобы перекрасить машину, достаточно поменять цвет одного материала.

В GLB у вершин есть атрибут `_AO` с запечённым затенением. Обычные просмотрщики его пропускают, страница из `viewer/` использует.

## Звуки

Все звуки вырезаны из настоящих записей, синтеза нет. Записи самого G 63 в открытом наборе не нашлось, поэтому моторы взяты у других машин: газ в студии записан с S63 AMG, запуск и остановка с Aston Martin, холостой ход и поездка с Jaguar XK.

`src/sounds.py` скачивает оригиналы из открытого набора [freesound-laion-640k](https://huggingface.co/datasets/benjamin-paine/freesound-laion-640k) и готовит файлы:

- находит в записи обороты двигателя по линии вспышек;
- режет запись Jaguar на куски с близкими оборотами, стыкует их вспышка к вспышке и делает ровные кольца от 690 до 6200 об/мин, отдельно под газом и без газа;
- подтягивает тембр колец к записи S63 AMG.

Jaguar на записи крутится до 4000 об/мин. Кольца на 4700 и 6200 сделаны из тех же кусков, ускоренных до нужных оборотов.

`viewer/sound.js` в поездке смешивает соседние кольца. При запуске и по кнопке «Газ» в студии звучит одна цельная запись, и тахометр идёт за ней.

```sh
cd src
pip install numpy scipy duckdb        # и ffmpeg
python sounds.py /tmp/g63-originals   # пишет ../viewer/snd и ../viewer/takes.js, около минуты
```

| Где звучит | Запись | Автор | Лицензия |
| --- | --- | --- | --- |
| Газ в студии | [S63 AMG V8 Engine Revs](https://freesound.org/s/505321/) | marcelweiss | CC0 |
| Запуск | [Aston Martin V8 Vantage start-up](https://freesound.org/s/547057/) | lmartins | CC BY 4.0 |
| Остановка | [Aston Exhaust 2](https://freesound.org/s/113180/) | victormalloy | CC0 |
| Холостой ход | [Jaguar XK idle 2](https://freesound.org/s/113201/) | victormalloy | CC0 |
| Мотор в поездке | [Jaguar XK revs and idle](https://freesound.org/s/113203/) | victormalloy | CC0 |
| Мотор в поездке | [Jaguar XK revs](https://freesound.org/s/113204/) | victormalloy | CC0 |
| Хлопки выхлопа | [Audi R8 Idling Reving Backfire](https://freesound.org/s/457733/) | Jonas_Jocys | CC BY 4.0 |
| Двери | [58FrontDoorNTG2 (Mercedes-Benz 190E 16V)](https://freesound.org/s/162531/) | Chippy569 | CC0 |
| Багажник | [SUV Hatch Open-Close](https://freesound.org/s/619247/) | nuncaconoci | CC0 |
| Замок | [car lock close](https://freesound.org/s/609175/) | klankbeeld | CC BY 4.0 |
| Реле поворотников | [Blinkr](https://freesound.org/s/484420/) | Dr. Macak | CC0 |
| Конусы | [Foley Object Container Drop](https://freesound.org/s/556263/) | Nox_Sound | CC0 |
| Удар | [Driving](https://freesound.org/s/489431/) | acarney2019 | CC0 |
| Визг шин | [R03-19-Old Auto Tire Skid](https://freesound.org/s/481668/) | craigsmith | CC0 |
| Шум дороги | [inside car 90 km asphalt](https://freesound.org/s/612011/) | klankbeeld | CC BY 4.0 |
| Ветер | [auto truck van int driving high speed highway window open](https://freesound.org/s/404978/) | kyles | CC0 |

Записи обрезаны и выровнены по громкости и тону. Условия лицензий: [CC0](https://creativecommons.org/publicdomain/zero/1.0/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Поездка

`viewer/drive.js` описывает машину без графики: кривая момента, девять передач с настоящими передаточными числами, сцепление шин, тормоза, ограничение 220 км/ч. Разгон до 100 км/ч занимает 5,2 с, торможение со 100 км/ч 36 м. `viewer/world.js` рисует бесконечный плоский мир: квадрат 400 на 400 м с перекрёстком, площадкой, деревьями и конусами повторяется во все стороны. `viewer/dash.js` рисует живые приборы.

Клавиши: W и S или стрелки (газ, тормоз и задний ход), A и D (руль), пробел (ручник), Q, E и F (поворотники и аварийка), C (камера), L (свет), M (звук), Esc (в студию). На телефоне руль и педали на экране.

## Пересборка

Нужны Python 3.13, пакеты `bpy==5.3.1 shapely scipy numpy pillow fonttools matplotlib` и Node.js. Для звуков свои пакеты, они указаны в разделе «Звуки».

```sh
export G63_OUT=/tmp/g63
cd src
python build.py                                   # g63.blend, около 20 секунд
python render.py $G63_OUT/r front34,dash 1200 32  # проверочные рендеры
python export.py                                  # затенение, тень и GLB без сжатия
npx @gltf-transform/cli weld $G63_OUT/g63-raw.glb $G63_OUT/g63-w.glb
npx @gltf-transform/cli quantize $G63_OUT/g63-w.glb ../g63.glb --quantize-position 14 --quantize-normal 10 --quantize-texcoord 12 --quantize-generic 8
```

То же самое с `viewer-raw.glb` даёт `viewer/viewer.glb`, в нём оба комплекта дисков. Этот файл весит 17 МБ и в git не хранится, перед запуском страницы его надо собрать. Кнопке скачивания нужен ещё `viewer/g63.glb`, это копия `g63.glb`.

Страницу надо открывать через сервер, например `npx serve viewer`. Из файла браузер модель не загрузит.

## Точность

Размеры и силуэт сверены с чертежом вида сбоку и спереди (`src/check_blueprint.py` накладывает рендер на чертёж). Сами чертежи в репозиторий не входят. Мелкие детали и салон сделаны по фотографиям на глаз. Капот не открывается, двигателя нет.
