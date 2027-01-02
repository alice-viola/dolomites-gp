// Which race the page shows: the lap of Trento, the road from Rovereto to Trento (?track=rovereto), the lake road from the border to Torbole (?track=garda), the climb from Chizzola to Polsa (?track=polsa), the climb from Trento to Monte Bondone (?track=bondone), the climb from Avio to the lake of Pra da Stua (?track=stua), the climb from Rovereto to Patone (?track=patone), or the climb from Villa Lagarina to the Lago di Cei (?track=cei). It is fixed for the life of the page, a change loads the page again.
const asked = globalThis.location ? new URLSearchParams(location.search).get('track') : globalThis.process?.env?.TRACK;
// marks: ends of the first two sectors, in metres. auto: seconds of the autopilot with each type of vehicle, the same as in the rival files (tools/timing_test.mjs compares them)
export const RACES = [
  { id: 'lap', key: 'trento-v10', name: 'Trento lap', km: '13.5 km', about: 'through the city and up to Povo', best: 'Best lap', marks: [4613, 9270], auto: { car: 283.690, lm: 315.286, gt: 357.869, rally: 419.134, tremalzo: 387.348, pasubio: 367.013, zugna: 373.175, marmolada: 377.818, bike: 380.104, gp: 363.190, sim: 308.147 } },
  { id: 'rovereto', key: 'rovereto-trento', name: 'Rovereto → Trento', km: '26 km', about: 'down the valley past Castel Beseno', best: 'Best time', marks: [8800, 17500], auto: { car: 382.957, lm: 410.823, gt: 472.048, rally: 588.565, tremalzo: 582.444, pasubio: 569.321, zugna: 575.934, marmolada: 543.684, bike: 519.773, gp: 472.535, sim: 398.640 } },
  { id: 'garda', key: 'gardesana-torbole', name: 'Gardesana → Torbole', km: '10.7 km', about: 'cliffs and galleries above the lake', best: 'Best time', marks: [5058, 7903], auto: { car: 143.143, lm: 164.436, gt: 197.260, rally: 241.642, tremalzo: 232.862, pasubio: 224.419, zugna: 227.629, marmolada: 217.945, bike: 216.431, gp: 200.237, sim: 155.088 } },
  { id: 'polsa', key: 'chizzola-polsa', name: 'Chizzola → Polsa', km: '15.5 km', about: 'hairpins up Monte Baldo', best: 'Best time', marks: [5318, 10166], auto: { car: 391.522, lm: 438.364, gt: 494.007, rally: 573.601, tremalzo: 518.942, pasubio: 484.602, zugna: 494.246, marmolada: 508.760, bike: 526.955, gp: 509.832, sim: 440.992 } },
  { id: 'bondone', key: 'trento-bondone', name: 'Trento → Monte Bondone', km: '17.4 km', about: 'forty hairpins and 1,350 m of climb', best: 'Best time', marks: [7191, 11616], auto: { car: 511.870, lm: 566.034, gt: 629.942, rally: 722.899, tremalzo: 646.065, pasubio: 608.743, zugna: 618.740, marmolada: 647.478, bike: 664.824, gp: 645.793, sim: 570.580 } },
  { id: 'stua', key: 'avio-pradastua', name: 'Avio → Pra da Stua', km: '11.4 km', about: 'under the cliffs to a mountain lake', best: 'Best time', marks: [4100, 7800], auto: { car: 287.032, lm: 322.031, gt: 364.970, rally: 425.910, tremalzo: 384.847, pasubio: 358.866, zugna: 365.960, marmolada: 378.283, bike: 397.688, gp: 386.046, sim: 321.089 } },
  { id: 'patone', key: 'rovereto-patone', name: 'Rovereto → Patone', km: '5.8 km', about: 'over the Adige and up the vineyards', best: 'Best time', marks: [2060, 3960], auto: { car: 132.485, lm: 148.932, gt: 169.503, rally: 199.810, tremalzo: 182.250, pasubio: 168.477, zugna: 172.474, marmolada: 175.336, bike: 185.024, gp: 178.453, sim: 145.210 } },
  { id: 'cei', key: 'lagarina-cei', name: 'Villa Lagarina → Lago di Cei', km: '11.8 km', about: 'hairpins and a wood to a small lake', best: 'Best time', marks: [4020, 7480], auto: { car: 261.080, lm: 296.206, gt: 339.345, rally: 399.446, tremalzo: 364.201, pasubio: 338.247, zugna: 345.607, marmolada: 353.283, bike: 366.582, gp: 353.718, sim: 292.673 } }];
export const TRACK = RACES.some(r => r.id === asked) ? asked : 'lap', ROAD = TRACK !== 'lap', GARDA = TRACK === 'garda', POLSA = TRACK === 'polsa', BONDONE = TRACK === 'bondone', STUA = TRACK === 'stua', PATONE = TRACK === 'patone', CEI = TRACK === 'cei', HIGH = POLSA || BONDONE || STUA || PATONE || CEI, CLIFF = GARDA || HIGH; // HIGH: a climb, with ground more than 500 m above the start of the heights. ROAD: one way, from a start to a finish. CLIFF: the ground model knows how steep the real rock is
// files that each race has for itself; the cars, leaves and so on are shared
const OWN = /^assets\/(track|line|retain|terrain|ground_class|ground_albedo|blocks|props|city|landmarks|dam|trees|street|vines|rail|over|water|far|far0|far1|far0_n|far1_n|mid|mid_n|mid_photo|acoustic|cams|rival|rival_lm|rival_gt|rival_rally|rival_tremalzo|rival_pasubio|rival_zugna|rival_marmolada|rival_bike|rival_gp|rival_sim|sails)\./;
export const own = u => ROAD ? u.replace(OWN, `assets/${TRACK}/$1.`) : u;
// the texts and places of a race. places: keys 1-9 of the free drive; cameras: speed cameras, [metre, limit]
const lapZone = s => s < 1300 || s > 11900 || s >= 9190 && s < 10500 ? 2 : s < 2350 || s >= 10500 ? 1 : 0;
export const RACE = { ...RACES.find(r => r.id === TRACK), ...GARDA ? {
  demo: 'AUTOPILOT', load: 'the lake', jump: 'keys 1–9 jump along the road', one: 'run', map: [160, 330], duomo: 10740,
  zone: s => s < 5058 ? 0 : s < 6500 || s > 9750 ? 2 : 1,
  places: [['The border', 138], ['Above the lake', 900], ['Galleria dei Titani', 1500], ['Galleria Casagranda', 4980], ['Riva del Garda', 5640], ['Viale Rovereto', 7000], ['Monte Brione', 7840], ['Ponte sul Sarca', 9220], ['Torbole, Lungolago', 10350]], cameras: [[1250, 70], [5300, 50], [7150, 50], [9050, 50], [10250, 50]]
} : POLSA ? {
  demo: 'AUTOPILOT', load: 'the mountain', jump: 'keys 1–9 jump along the road', one: 'run', map: [300, 215], duomo: 6300,
  zone: s => s > 15200 ? 2 : s < 500 || s > 2650 && s < 3000 || s > 5900 && s < 6750 || s > 7800 && s < 8250 ? 1 : 0,
  places: [['Chizzola', 170], ['Under the rocks', 2200], ['Zembrae', 2800], ['Strada Castel Saiori', 4860], ['Saccone', 6040], ['Prada', 7840], ['Seandre di Brentonico', 10300], ['Hairpins below Polsa', 13400], ['Polsa', 15300]], cameras: [[2760, 50], [6420, 50], [8020, 50], [15380, 50]]
} : BONDONE ? {
  demo: 'AUTOPILOT', load: 'the mountain', jump: 'keys 1–9 jump along the road', one: 'run', map: [215, 290], duomo: 3820,
  zone: s => s > 17380 || s > 3440 && s < 3990 || s > 12960 && s < 13430 ? 2 : s < 420 || s > 8650 && s < 9100 || s > 14570 && s < 14870 ? 1 : 0,
  places: [['The start', 262], ['Sant’Antonio', 1500], ['Sardagna', 3500], ['Hairpins above Sardagna', 5200], ['Candriai', 8700], ['Vaneze', 12960], ['Norge', 14560], ['The meadows', 16700], ['Vason', 17400]], cameras: [[3600, 50], [8900, 50], [13250, 50], [17480, 50]]
} : STUA ? {
  demo: 'AUTOPILOT', load: 'the mountain', jump: 'keys 1–9 jump along the road', one: 'run', map: [165, 290], duomo: 420,
  zone: s => s < 760 || s > 11300 ? 1 : 0,
  places: [['The start', 262], ['Valle dei Molini', 1400], ['Bridge over the Aviana', 2420], ['First hairpins', 3050], ['Under the cliff', 4560], ['Piazzo', 5180], ['Hairpins above Piazzo', 6000], ['Fratte Grande', 7860], ['Pra da Stua', 11500]], cameras: [[420, 50], [5300, 50], [11350, 50]]
} : PATONE ? {
  demo: 'AUTOPILOT', load: 'the vineyards', jump: 'keys 1–9 jump along the road', one: 'run', map: [165, 270], duomo: 5745,
  zone: s => s > 5740 ? 2 : s < 830 || s > 1480 && s < 2000 || s > 3180 && s < 3460 ? 1 : 0,
  places: [['Bridge over the Adige', 98], ['Via Cornalè', 500], ['Bridge over the motorway', 950], ['First hairpin', 1290], ['Isera', 1700], ['Reviano', 2480], ['Folaso', 3340], ['Above the valley', 4300], ['Patone', 5620]], cameras: [[640, 50], [1700, 50], [3340, 50], [5700, 30]]
} : CEI ? {
  demo: 'AUTOPILOT', load: 'the mountain', jump: 'keys 1–9 jump along the road', one: 'run', map: [165, 290], duomo: 7840,
  zone: s => s > 7640 && s < 8060 ? 2 : s < 1420 || s > 2300 && s < 3420 || s > 11300 && s < 11560 ? 1 : 0,
  places: [['The sports ground', 170], ['Molini', 1200], ['Pedersano', 2640], ['The gorge', 4200], ['Tunnel in the rock', 5480], ['Hairpins in the wood', 6100], ['Castellano', 7700], ['Above Castellano', 9000], ['Lago di Cei', 11780]], cameras: [[700, 50], [2900, 50], [7740, 50], [11480, 50]]
} : ROAD ? {
  demo: 'AUTOPILOT', load: 'the valley', jump: 'keys 1–9 jump along the road', one: 'run', map: [150, 400], duomo: 25863,
  // how much neon a rainy night shows: 2 centre, 1 town, 0 country. From 21,600 on it is the lap's own road, 12,345 m further on
  zone: s => s > 21600 ? lapZone(s - 12345) : s < 700 || s > 7480 && s < 8280 ? 2 : s < 5300 ? 1 : 0,
  places: [['Rovereto, Corso Bettini', 143], ['Volano', 3950], ['Castel Pietra', 6420], ['Castel Beseno', 7180], ['Calliano', 7620], ['Murazzi tunnel', 10520], ['Mattarello', 15400], ['Bypass di Ravina', 20900], ['Via Sanseverino', 22785]], cameras: [[1750, 30], [7900, 30], [15300, 90], [22250, 50], [23765, 50]]
} : {
  demo: 'AUTOPILOT LAP', load: 'the city', jump: 'keys 1–9 jump around the city', one: 'lap', map: [236, 236], duomo: 0, zone: lapZone,
  places: [['Piazza Duomo', 40], ['Castello del Buonconsiglio', 1090], ['Fersina gorge bridge', 2840], ['Povo', 4560], ['San Bartolameo', 7560], ['Gocciadoro', 8200], ['Corso Tre Novembre', 9160], ['Via Sanseverino', 10440], ['Ponte San Lorenzo', 11900]], cameras: [[1985, 50], [6640, 50], [9905, 50], [11420, 50]]
} };
