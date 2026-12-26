// What can be driven. A new type of vehicle is one more entry in KIND: it gets its own best times and its own autopilot times.
import { createCar } from '../car/model.js'; import { createBike } from '../car/bike.js'; import { CARS, carById } from '../car/cars.js'; import { Car, Pilot } from './physics.js'; import { Bike, BikePilot } from './bike.js'; import { LeMans, LeMansPilot } from './lemans.js'; import { Gp, GpPilot } from './gp500.js';

// the model of a rarer vehicle: its program file is loaded with it
const later = (file, name, stand) => o => import(file).then(m => m[name](o)).catch(e => { console.warn(file, e); return stand(o); });
// one, many: its names in the menu, types with the same many share a tab of the garage; list: its vehicles, each with id, name, hp, text and the colour of its mark in the garage; key: end of the name under which its best times are stored; its autopilot times are in js/world/place.js
// make: its model; body: its physics on a road; pilot: its autopilot; engine: its sound
export const KIND = {
  car: { one: 'race car', many: 'Race cars', make: createCar, body: (T, id) => new Car(T, carById(id)), pilot: c => new Pilot(c, .93), rival: 'assets/rival.bin', key: '', engine: 'v10', kg: 640, list: CARS.map(c => ({ id: c.id, name: c.name, hp: c.engine.hp, text: c.text, mark: c.mark })),
    about: 'All eight share one shape. Over a Trento lap they finish about a tenth of a second apart, so pick the one you like.', tc: 'Stops the wheels from spinning' },
  lm: { one: 'Le Mans car', many: 'Le Mans', make: later('../car/lm.js', 'createLm', createCar), body: T => new LeMans(T), pilot: c => new LeMansPilot(c, .93), rival: 'assets/rival_lm.bin', key: '-lm', engine: 'rotary', kg: 830, list: [{ id: 'adamello', name: 'Adamello R4', hp: 690, text: 'Four rotors, about 320 km/h', mark: '#f0561d' }],
    about: 'A closed car for 24-hour races. It weighs more than the race cars, but the engine pulls from low revs, and it has headlights.', tc: 'Stops the wheels from spinning' },
  bike: { one: 'motorbike', many: 'Motorbikes', make: createBike, body: T => new Bike(T, { id: 'paganella' }), pilot: c => new BikePilot(c, .93), rival: 'assets/rival_bike.bin', key: '-bike', engine: 'four', kg: 193, list: [{ id: 'paganella', name: 'Paganella 600', hp: 119, text: 'Four cylinders, about 260 km/h', mark: '#2a3fd0' }],
    about: 'The arrow keys set how far it leans, and the lean makes the turn. Without a key it goes straight on.', tc: 'Off: the front wheel can come up' },
  gp: { one: 'motorbike', many: 'Motorbikes', make: later('../car/gp.js', 'createGp', createBike), body: T => new Gp(T, { id: 'brenta' }), pilot: c => new GpPilot(c, .93), rival: 'assets/rival_gp.bin', key: '-gp', engine: 'gp', kg: 130, list: [{ id: 'brenta', name: 'Brenta 500', hp: 177, text: 'Two-stroke V4, about 310 km/h', mark: '#d8141c' }],
    about: 'More power than the 600 and a third less weight. Below 9,000 rpm little happens, above it everything at once.', tc: 'Off: the front wheel comes up and the rear one slides' }
};
export const VEHICLES = Object.entries(KIND).flatMap(([kind, k]) => k.list.map(v => ({ ...v, kind })));
