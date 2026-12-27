// What a hit against a wall costs, the same rule for every vehicle. c.crash: by how many m/s the walls have changed its speed within about the last quarter of a second.
// The harder the wall presses, the deeper the bodywork digs in and the more speed goes; a light touch costs little. From HARD on (15 m/s = 54 km/h) a real one would be a wreck: the lap or sector does not count (timing.js).
// No help for the driver in here: it only takes speed away. Runs in Node. Test: node tools/wall_test.mjs
import { exact as Math } from './exact.js';
export const HARD = 15, BITE = 3; // BITE: m/s lost along the wall for each m/s the wall takes across it, when it presses with HARD or more
/** Before every tick. */
export const calm = (c, dt) => { c.crash *= Math.exp(-dt * 4); c.hard = false; };
/** The wall has changed the speed by dv. Returns how deep it bites, 0 … 1. */
export const press = (c, dv) => { const was = c.crash; c.crash += dv; if (was < HARD && c.crash >= HARD) c.hard = true; return Math.min(1, c.crash / HARD); };
