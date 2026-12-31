// What can be driven. A new type of vehicle is one more entry in KIND: it gets its own best times and its own autopilot times.
import { createCar } from '../car/model.js'; import { createBike } from '../car/bike.js'; import { CARS, carById } from '../car/cars.js'; import { Car, Pilot } from './physics.js'; import { Sim, SimPilot } from './sim.js'; import { Bike, BikePilot } from './bike.js'; import { LeMans, LeMansPilot } from './lemans.js'; import { Gt, GtPilot } from './gt.js'; import { Rally, RallyPilot } from './rally.js'; import { Gp, GpPilot } from './gp500.js';

// the model of a rarer vehicle: its program file is loaded with it
const later = (file, name) => o => import(file).then(m => m[name](o));
// one, many: its names in the menu, types with the same many share a tab of the garage; list: its vehicles, each with id, name, hp, text and the colour of its mark in the garage; key: end of the name under which its best times are stored; its autopilot times are in js/world/place.js
// make: its model; body: its physics on a road; pilot: its autopilot; engine: its sound; pics: whose pictures the time attack shows; alone: its times stay on this computer, it has no rankings and no groups
export const KIND = {
  car: { one: 'race car', many: 'Race cars', make: createCar, body: (T, id) => new Car(T, carById(id)), pilot: c => new Pilot(c, .93), rival: 'assets/rival.bin', key: '', engine: 'v10', kg: 640, list: CARS.map(c => ({ id: c.id, name: c.name, hp: c.engine.hp, text: c.text, mark: c.mark })),
    about: 'All eight share one shape. Over a Trento lap they finish about a tenth of a second apart, so pick the one you like.', tc: 'Stops the wheels from spinning' },
  lm: { one: 'endurance car', many: 'Endurance', make: later('../car/lm.js', 'createLm'), body: T => new LeMans(T), pilot: c => new LeMansPilot(c, .93), rival: 'assets/rival_lm.bin', key: '-lm', engine: 'rotary', kg: 830, list: [{ id: 'adamello', name: 'Adamello R4', hp: 690, text: 'Four rotors, about 320 km/h', mark: '#0f6c7c' }],
    about: 'A closed car for 24-hour races. It weighs more than the race cars, but the engine pulls from low revs, and it has headlights.', tc: 'Stops the wheels from spinning' },
  gt: { one: 'GT car', many: 'GT', make: later('../car/gt.js', 'createGt'), body: T => new Gt(T), pilot: c => new GtPilot(c, .93), rival: 'assets/rival_gt.bin', key: '-gt', engine: 'flat6', kg: 1250, list: [{ id: 'carega', name: 'Carega GT', hp: 530, text: 'Flat six behind the axle, about 285 km/h', mark: '#b81f33' }],
    about: 'Heavier and slower than the race cars, and easier to place: it slides late and gently. Traction control and anti-lock brakes are part of the car.', tc: 'Stops the wheels from spinning' },
  rally: { one: 'rally car', many: 'Rally', make: later('../car/baldo.js', 'createBaldo'), body: T => new Rally(T), pilot: c => new RallyPilot(c, .93), rival: 'assets/rival_rally.bin', key: '-rally', engine: 'flat6', kg: 1370, alone: true, list: [{ id: 'baldo', name: 'Baldo Turbo 4', hp: 315, text: 'Two-litre turbo and four-wheel drive, about 245 km/h', mark: '#c9331f' }],
    about: 'The only one that drives all four wheels: it leaves the corners without wheelspin. The turbo needs a moment before it pulls.', tc: 'Four driven wheels hardly ever spin' },
  bike: { one: 'motorbike', many: 'Motorbikes', make: createBike, body: T => new Bike(T, { id: 'paganella' }), pilot: c => new BikePilot(c, .93), rival: 'assets/rival_bike.bin', key: '-bike', engine: 'four', kg: 193, list: [{ id: 'paganella', name: 'Paganella 600', hp: 119, text: 'Four cylinders, about 260 km/h', mark: '#2a3fd0' }],
    about: 'The arrow keys set how far it leans, and the lean makes the turn. Without a key it goes straight on.', tc: 'Off: the front wheel can come up' },
  gp: { one: 'motorbike', many: 'Motorbikes', make: later('../car/gp.js', 'createGp'), body: T => new Gp(T, { id: 'brenta' }), pilot: c => new GpPilot(c, .93), rival: 'assets/rival_gp.bin', key: '-gp', engine: 'gp', kg: 130, list: [{ id: 'brenta', name: 'Brenta 500', hp: 177, text: 'Two-stroke V4, about 310 km/h', mark: '#d8141c' }],
    about: 'More power than the 600 and a third less weight. Below 9,000 rpm little happens, above it everything at once.', tc: 'Off: the front wheel comes up and the rear one slides' },
  sim: { one: 'race car', many: 'Simulation', make: createCar, body: T => new Sim(T), pilot: c => new SimPilot(c, .93), rival: 'assets/rival_sim.bin', key: '-sim', engine: 'v10', kg: 640, pics: 'car', alone: true, list: [{ id: 'sim', name: 'V10 Simulation', hp: 950, text: 'As close to a car of 2005 as we can get', mark: '#e8e8ea' }],
    about: 'Nothing steers or brakes for you. Hard braking locks the wheels, cold tyres slide, and the wings need speed. It has its own best times, but no rankings, and the colours of your race car.', tc: 'Full for the keyboard. Off: wheelspin up to 200 km/h' }
};
// the option that holds the traction control: the simulation has its own, because it starts with Full
export const tcOf = kind => kind === 'sim' ? 'tcSim' : 'tc';
export const VEHICLES = Object.entries(KIND).flatMap(([kind, k]) => k.list.map(v => ({ ...v, kind })));
