// Which race the page shows: the lap of Trento, the road from Rovereto to Trento (?track=rovereto), or the lake road from the border to Torbole (?track=garda). It is fixed for the life of the page, a change loads the page again.
const asked = globalThis.location ? new URLSearchParams(location.search).get('track') : globalThis.process?.env?.TRACK;
export const RACES = [
  { id: 'lap', key: 'trento-v10', name: 'Trento lap', km: '13.5 km', about: 'closed lap through the city and up to Povo', best: 'Best lap' },
  { id: 'rovereto', key: 'rovereto-trento', name: 'Rovereto → Trento', km: '26 km', about: 'through the valley, past Castel Beseno', best: 'Best time' },
  { id: 'garda', key: 'gardesana-torbole', name: 'Gardesana → Torbole', km: '10.7 km', about: 'cliffs and galleries along Lake Garda', best: 'Best time' }];
export const TRACK = RACES.some(r => r.id === asked) ? asked : 'lap', ROAD = TRACK !== 'lap', GARDA = TRACK === 'garda'; // ROAD: one way, from a start to a finish
// files that each race has for itself; the cars, leaves and so on are shared
const OWN = /^assets\/(track|line|retain|terrain|ground_class|ground_albedo|blocks|props|city|landmarks|trees|street|vines|rail|over|water|far|far0|far1|far0_n|far1_n|mid|mid_n|mid_photo|acoustic|cams|rival|rival_bike|sails)\./;
export const own = u => ROAD ? u.replace(OWN, `assets/${TRACK}/$1.`) : u;
// the texts and places of a race. places: keys 1-9 of the free drive; cameras: speed cameras, [metre, limit]; marks: ends of the first two sectors
const lapZone = s => s < 1300 || s > 11900 || s >= 9190 && s < 10500 ? 2 : s < 2350 || s >= 10500 ? 1 : 0;
export const RACE = { ...RACES.find(r => r.id === TRACK), ...GARDA ? {
  tag: '10.7 km along Lake Garda, from the regional border to Torbole', all: 'The whole road, no clock', demo: 'AUTOPILOT', load: 'the lake', jump: 'keys 1–9 jump along the road', watch: 'Watch a run', one: 'run', marks: [5058, 7903], map: [160, 330], duomo: 10740,
  zone: s => s < 5058 ? 0 : s < 6500 || s > 9750 ? 2 : 1,
  places: [['The border', 138], ['Above the lake', 900], ['Galleria dei Titani', 1500], ['Galleria Casagranda', 4980], ['Riva del Garda', 5640], ['Viale Rovereto', 7000], ['Monte Brione', 7840], ['Ponte sul Sarca', 9220], ['Torbole, Lungolago', 10350]], cameras: [[1250, 70], [5300, 50], [7150, 50], [9050, 50], [10250, 50]]
} : ROAD ? {
  tag: '26 km on the real road from Rovereto to Trento', all: 'The whole road, no clock', demo: 'AUTOPILOT', load: 'the valley', jump: 'keys 1–9 jump along the road', watch: 'Watch a run', one: 'run', marks: [8800, 17500], map: [150, 400], duomo: 25863,
  // how much neon a rainy night shows: 2 centre, 1 town, 0 country. From 21,600 on it is the lap's own road, 12,345 m further on
  zone: s => s > 21600 ? lapZone(s - 12345) : s < 700 || s > 7480 && s < 8280 ? 2 : s < 5300 ? 1 : 0,
  places: [['Rovereto, Corso Bettini', 143], ['Volano', 3950], ['Castel Pietra', 6420], ['Castel Beseno', 7180], ['Calliano', 7620], ['Murazzi tunnel', 10520], ['Mattarello', 15400], ['Bypass di Ravina', 20900], ['Via Sanseverino', 22785]], cameras: [[1750, 30], [7900, 30], [15300, 90], [22250, 50], [23765, 50]]
} : {
  tag: '13.5 km through the real streets of Trento', all: 'The whole lap, no clock', demo: 'AUTOPILOT LAP', load: 'the city', jump: 'keys 1–9 jump around the city', watch: 'Watch a lap', one: 'lap', marks: [4613, 9270], map: [236, 236], duomo: 0, zone: lapZone,
  places: [['Piazza Duomo', 40], ['Castello del Buonconsiglio', 1090], ['Fersina gorge bridge', 2840], ['Povo', 4560], ['San Bartolameo', 7560], ['Gocciadoro', 8200], ['Corso Tre Novembre', 9160], ['Via Sanseverino', 10440], ['Ponte San Lorenzo', 11900]], cameras: [[1985, 50], [6640, 50], [9905, 50], [11420, 50]]
} };
