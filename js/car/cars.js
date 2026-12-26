// The eight cars: one shape, eight liveries (by id), eight slightly different engines. Names: mountains, a town and a river around the circuit.
// engine: hp = power, low = torque at low revs compared with Bondone (.05 = 5 % more), cut = rev limiter; see makeEngine() in js/game/physics.js.
// mark: its colour in the list of the garage
// Balanced with the autopilot, table: node tools/sim.mjs .93 cars
export const CARS = [
  { id: 'bondone', name: 'Bondone', no: 7, engine: { hp: 950, low: 0, cut: 19250 }, text: 'Even power at all revs', mark: '#c9ced8' },
  { id: 'trento', name: 'Trento', no: 10, engine: { hp: 947, low: .025, cut: 19300 }, text: 'More power at low revs', mark: '#2b46c4' },
  { id: 'marzola', name: 'Marzola', no: 3, engine: { hp: 958, low: -.035, cut: 19450 }, text: 'Strong at high revs', mark: '#d8263c' },
  { id: 'vigolana', name: 'Vigolana', no: 12, engine: { hp: 941, low: .05, cut: 19100 }, text: 'Strong out of slow corners', mark: '#f2f4fa' },
  { id: 'lagorai', name: 'Lagorai', no: 21, engine: { hp: 936, low: .06, cut: 18850 }, text: 'Most torque, lowest revs', mark: '#1f6b57' },
  { id: 'calisio', name: 'Calisio', no: 14, engine: { hp: 965, low: -.06, cut: 19600 }, text: 'Most power, needs high revs', mark: '#f2bd1d' },
  { id: 'adige', name: 'Adige', no: 9, engine: { hp: 955, low: -.01, cut: 19650 }, text: 'Highest revs, smooth', mark: '#5cb8e6' },
  { id: 'stivo', name: 'Stivo', no: 27, engine: { hp: 944, low: .02, cut: 18950 }, text: 'Good torque, shifts early', mark: '#f0503a' },
];
/** The car with this id, or the first one for an id that does not exist (any more). */
export const carById = id => CARS.find(c => c.id === id) || CARS[0];
