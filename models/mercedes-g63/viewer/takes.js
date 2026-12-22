// Made by ../src/sounds.py. Real recordings only; who made them is listed at the end.
export const ROLL = 0.12;
export const V8 = [   // file, engine speed of the recording, 1 on the gas / 0 off it / null both, length of the loop in seconds
  ["v8-idle", 691.9, null, 6.416667],
  ["v8-900-off", 900, 0, 3.2],
  ["v8-1300-off", 1300, 0, 3.230771],
  ["v8-1300-gas", 1300, 1, 3.230771],
  ["v8-1850-off", 1850, 0, 3.178375],
  ["v8-1850-gas", 1850, 1, 3.178375],
  ["v8-2600-off", 2600, 0, 3.184625],
  ["v8-2600-gas", 2600, 1, 3.184625],
  ["v8-3500-off", 3500, 0, 3.188563],
  ["v8-3500-gas", 3500, 1, 3.188563],
  ["v8-4700-off", 4700, 0, 3.191479],
  ["v8-4700-gas", 4700, 1, 3.191479],
  ["v8-6200-off", 6200, 0, 3.193542],
  ["v8-6200-gas", 6200, 1, 3.193542],
];
export const BEDS = {"road": 6.0, "wind": 5.0, "skid": 1.55};
export const SHOTS = {"start": ["start"], "stop": ["stop"], "rev": ["rev"], "doorOpen": ["doorOpen-1", "doorOpen-2", "doorOpen-3"], "doorClose": ["doorClose-1", "doorClose-2", "doorClose-3", "doorClose-4"], "gateOpen": ["gateOpen"], "gateClose": ["gateClose"], "lock": ["lock"], "tickOn": ["tickOn-1", "tickOn-2"], "tickOff": ["tickOff-1", "tickOff-2", "tickOff-3"], "cone": ["cone-1", "cone-2", "cone-3"], "bump": ["bump"], "pop": ["pop-1", "pop-2", "pop-3", "pop-4", "pop-5", "pop-6", "pop-7"]};
export const START = [[0.92, 915], [1.0, 1175], [1.08, 1622], [1.16, 2012], [1.25, 2137], [1.33, 2167], [1.41, 2149], [1.49, 2074], [1.56, 1975], [1.64, 1863], [1.72, 1770], [1.81, 1692], [1.89, 1636], [1.97, 1585], [2.05, 1548], [2.13, 1492], [2.21, 1432], [2.29, 1411], [2.37, 1367], [2.45, 1357], [2.53, 1333], [2.61, 1309], [2.69, 1290], [2.77, 1277], [2.85, 1256], [2.93, 1255], [3.01, 1255], [3.09, 1272]];   // seconds, rpm: the engine catches at the first point
export const REV = [[0, 881], [0.08, 881], [0.15, 1080], [0.25, 1550], [0.35, 2050], [0.45, 2260], [0.62, 2230], [0.73, 1950], [0.9, 1700], [1.06, 1500], [1.2, 1650], [1.35, 2080], [1.55, 2450], [1.7, 3000], [1.8, 3400], [2.0, 3050], [2.2, 2450], [2.4, 2050], [2.55, 1850], [2.65, 1950], [2.8, 2650], [2.95, 3400], [3.2, 3500], [3.4, 3050], [3.6, 2700], [3.8, 2400], [4.1, 2100], [4.35, 1780], [4.66, 1480], [4.97, 1180], [5.25, 990], [5.5, 923], [5.82, 900]];
export const CREDITS = [
  ["газ в студии", "S63 AMG V8 Engine Revs", "marcelweiss", "CC0", 505321],
  ["запуск", "Aston Martin V8 Vantage start-up", "lmartins", "CC BY 4.0", 547057],
  ["остановка", "Aston Exhaust 2", "victormalloy", "CC0", 113180],
  ["холостой ход", "Jaguar XK idle 2", "victormalloy", "CC0", 113201],
  ["мотор в поездке", "Jaguar XK revs and idle", "victormalloy", "CC0", 113203],
  ["мотор в поездке", "Jaguar XK revs", "victormalloy", "CC0", 113204],
  ["хлопки выхлопа", "Audi R8 Idling Reving Backfire", "Jonas_Jocys", "CC BY 4.0", 457733],
  ["двери", "58FrontDoorNTG2 (Mercedes-Benz 190E 16V)", "Chippy569", "CC0", 162531],
  ["багажник", "SUV Hatch Open-Close", "nuncaconoci", "CC0", 619247],
  ["замок", "car lock close", "klankbeeld", "CC BY 4.0", 609175],
  ["реле поворотников", "Blinkr", "Dr. Macak", "CC0", 484420],
  ["конусы", "Foley Object Container Drop", "Nox_Sound", "CC0", 556263],
  ["удар", "Driving", "acarney2019", "CC0", 489431],
  ["визг шин", "R03-19-Old Auto Tire Skid", "craigsmith", "CC0", 481668],
  ["шум дороги", "inside car 90 km asphalt", "klankbeeld", "CC BY 4.0", 612011],
  ["ветер", "auto truck van int driving high speed highway window open", "kyles", "CC0", 404978],
];
