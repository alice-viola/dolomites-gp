// What can be driven. A new type of vehicle is one more entry in KIND: it gets its own tab in the garage, its own best times and its own autopilot times.
import { createCar } from '../car/model.js'; import { createBike } from '../car/bike.js'; import { CARS } from '../car/cars.js';

// one, many: its names in the menu; list: its vehicles, each with id, name, hp, text and the colour of its mark in the garage; key: end of the name under which its best times are stored; its autopilot times are in js/world/place.js
export const KIND = {
  car: { one: 'race car', many: 'Race cars', make: createCar, rival: 'assets/rival.bin', key: '', engine: 'v10', kg: 640, list: CARS.map(c => ({ id: c.id, name: c.name, hp: c.engine.hp, text: c.text, mark: c.mark })),
    about: 'All eight share one shape. Over a Trento lap they finish about a tenth of a second apart, so pick the one you like.', tc: 'Stops the wheels from spinning' },
  bike: { one: 'motorbike', many: 'Motorbikes', make: createBike, rival: 'assets/rival_bike.bin', key: '-bike', engine: 'four', kg: 193, list: [{ id: 'paganella', name: 'Paganella 600', hp: 119, text: 'Four cylinders, about 260 km/h', mark: '#2a3fd0' }],
    about: 'The arrow keys set how far it leans, and the lean makes the turn. Without a key it goes straight on.', tc: 'Off: the front wheel can come up' }
};
export const VEHICLES = Object.entries(KIND).flatMap(([kind, k]) => k.list.map(v => ({ ...v, kind })));
