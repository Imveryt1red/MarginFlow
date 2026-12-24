# Как собирается карта

Игре эта папка не нужна. Она пригодится, чтобы изменить генератор или собрать карту заново из свежих данных.

## Что нужно

- Python 3.11+: `pip install numpy scipy shapely pyproj pillow rasterio mapbox_earcut triangle affine`
- шрифт Inter в системе (его ищет `fc-match`), он нужен только для вывесок
- Godot 4.3+ для перевода пакетов в сцены
- рабочая папка: около 1,5 ГБ для исходных данных и ещё 1 ГБ для промежуточных файлов

## Порядок

```bash
export NK_WORK=/путь/к/рабочей/папке
cd tools

# 1. данные
python fetch.py            # OpenStreetMap, рельеф, деревья, землепокров, снимки Sentinel-2
python groundtint.py       # цвет земли, хвойные леса
python terrain.py          # голая земля, уровни воды, продольные профили дорог
python classify.py         # что за здание: вид, этажность, крыша, цвет
python plan.py             # отводит дома с проезжей части, размечает подъезды и балконы
python infill.py           # дома частного сектора и дачи там, где в OpenStreetMap их нет
python lights.py           # перекрёстки со светофорами: стойки, стоп-линии, фазы
python yards.py            # участки частного сектора, заборы, сараи, грядки, гаражи
python poi.py              # вывески, адреса, остановки

# 2. текстуры и модели
T=../novokuznetsk/textures
for t in ground mat open fence foliage misc lens signs; do python tex_$t.py $T; done
python models.py $NK_WORK/pack_models $NK_WORK/pack_demo

# 3. участки карты (можно запустить несколько частей параллельно: 0 3, 1 3, 2 3)
python build_all.py $NK_WORK/pack_all 0 1
python data.py $NK_WORK/pack_data
python far.py $NK_WORK/pack_far $T tex

# 4. перевод в сцены Godot
cd ..
for p in all:chunks models:models data:data far:far; do
  godot --headless --path . --script tools/godot/convert.gd -- $NK_WORK/pack_${p%%:*} res://novokuznetsk/${p##*:} 0 1
done
godot --headless --path . --script tools/godot/convert.gd -- $NK_WORK/pack_demo res://demo 0 1
godot --headless --path . --import
```

Дальние деревья (`textures/impostor.webp`) снимаются с готовых моделей: `tools/godot/impostor.gd`, затем
`tex_impostor.py`. Повторять это нужно, только если изменились деревья.

Случайные решения привязаны к номерам объектов OpenStreetMap, поэтому из тех же данных выходит тот же город.

## Версия для телефона

`python phone.py <новая папка>` делает облегчённую копию готового проекта для сборки APK (нужны `pillow` и
`zstandard`). Дальше откройте копию в Godot, поставьте шаблоны экспорта и Android SDK, укажите в пресете ключ подписи.

## Проверки

| Команда | Что проверяет |
|---|---|
| `python build_all.py ...` | в конце сам пишет, что стоит на проезжей части или на рельсах и где остаётся меньше 2,7 м |
| `godot --headless --fixed-fps 60 --path . --script tools/godot/test_lights.gd` | фазы, направления и сигналы всех светофоров |
| `godot --headless --fixed-fps 60 --path . --script tools/godot/test_drive.gd -- 11 240 -2500,1870` | автопилот едет 240 секунд от точки (x, z): толчки, застревания, провалы |
| `godot --path . --script tools/godot/view.gd -- снимок "x,h,z,tx,th,tz;час"` | снимок карты с любой точки |

## Где что лежит

| Файлы | Содержание |
|---|---|
| `geo.py`, `network.py`, `city.py` | проекция, сеть дорог, общий доступ к данным |
| `terrain.py`, `layout.py`, `roads.py` | рельеф, раскладка покрытий, полотно, бордюры, мосты, рельсы, разметка |
| `footprints.py`, `classify.py`, `conflicts.py`, `plan.py` | контуры, вид зданий, сдвиги и арки, план фасадов |
| `infill.py` | недостающие частные дома и дачи: вдоль улиц, где на снимках Sentinel-2 меньше зелени |
| `houses.py`, `landmarks.py`, `meshkit.py` | модели домов и заметных зданий |
| `props.py`, `models.py`, `yards.py`, `lights.py` | фонари, знаки, деревья, машины, заборы, светофоры |
| `chunk.py`, `collide.py`, `build_all.py`, `data.py`, `far.py` | сборка участков, столкновения, таблицы, дальний план |
| `data/survey_raw.json` | этажность по длине теней, измеренная на снимках |
| `data/checked.json` | 621 здание, проверенное по снимкам: вид, этажность, крыша, цвет (ключ: номер в OpenStreetMap) |
| `data/traced.json` | обмеренные по снимкам контуры, галереи и список снесённых зданий (координаты готовой карты) |
| `data/ponds.json` | пруды, обведённые по снимкам: в OpenStreetMap их контур грубый или его нет |

## Как поправить отдельное здание

- Номер здания виден в адресе объекта на openstreetmap.org. Вид, этажность, крышу и цвет задайте строкой
  в `data/checked.json`, свой контур в `data/traced.json`.
- Объездной путь дороги задаётся таблицей `MOVED` в `network.py`, трубы и копёр списками `STACKS` и
  `HEADFRAME` в `landmarks.py`.
- Чтобы убрать дома, расставленные по правилу, пропустите `infill.py`.
- Затем запустите `classify.py`, `plan.py`, `infill.py`, `yards.py`, `poi.py` и пересоберите нужные участки:
  `python -c "from chunk import *; c = prepare(City()); write(build(c, -5, 3), '$NK_WORK/pack_all')"`.
