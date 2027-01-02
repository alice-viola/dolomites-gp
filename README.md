[![DolomitesGP: the Adamello R4 on the lake road above Lake Garda](docs/dolomitesgp.jpg)](https://dolomitesgp.com)

# DolomitesGP

A 2000s single-seater with a V10 engine, an endurance car with four rotors, a GT car with a flat six, five rally cars with four-wheel drive (one of the wild years around 1985, one of the early nineties, three of today), a 500 cc two-stroke GP bike or a 600 cc racing motorbike, on real roads in Trentino. One game, eight races: a closed 13.5 km lap through the streets of Trento, 26 km one way from Rovereto to Trento, 10.7 km along Lake Garda to Torbole, 15.5 km uphill from Chizzola to Polsa, 17.4 km with forty hairpins from Trento up to Monte Bondone, 11.4 km under the cliffs from Avio up to the lake of Pra da Stua, 5.8 km from Rovereto over the Adige up to Patone, and 11.8 km from Villa Lagarina up to the Lago di Cei.
It runs in the browser: three.js, no build step.

**Play: https://dolomitesgp.com**

It needs a computer with a keyboard or a gamepad, and a current Chrome, Edge or Safari. The first visit loads about 63 MB for the lap, 87 MB for the road from Rovereto, 48 MB for the lake road, 51 MB for the climb to Polsa, 57 MB for the climb to Monte Bondone, 45 MB for the climb to Pra da Stua, 37 MB for the climb to Patone and 48 MB for the climb to the Lago di Cei; each race loads only when it is chosen.

## Run it locally

```bash
python3 serve.py
```

Open http://localhost:8791 in Chrome or Safari and click once (the browser starts sound only after a click).

The start page offers **Free drive** and **Time attack**. The bar at the bottom holds the vehicle, the weather and the time of day. Mouse, arrow keys and gamepad reach everything. Each race has its own world, so a start on another road loads the page again; the address also accepts `?track=rovereto`, `?track=garda`, `?track=polsa`, `?track=bondone`, `?track=stua`, `?track=patone` and `?track=cei`. Each race keeps its own best time and ghost.

| Race | Road |
|---|---|
| Trento lap | 13.5 km, closed: Piazza Duomo, Buonconsiglio castle, up to Povo and back along the river. Autopilot: V10 car 4:44, V10 Simulation 5:08, endurance car 5:15, GT car 5:58, 500 6:03, 600 6:20, rally cars 6:07 (Pasubio), 6:13 (Zugna), 6:18 (Marmolada), 6:27 (Tremalzo) and 6:59 (Baldo) |
| Rovereto → Trento | 26 km, one way: Corso Bettini in Rovereto, Volano, Calliano, the SS12 and the bypass along the Adige, finish in Piazza Duomo. Autopilot: V10 car 6:23, V10 Simulation 6:39, endurance car 6:51, GT car 7:52, 500 7:53, 600 8:40, rally cars 9:04, 9:29, 9:36, 9:42 and 9:49 |
| Gardesana → Torbole | 10.7 km, one way: the SS45bis from the border with Lombardy, tunnels and galleries above the lake, Riva del Garda, under Monte Brione, finish on the lakeside in Torbole. Autopilot: V10 car 2:23, V10 Simulation 2:35, endurance car 2:44, GT car 3:17, 500 3:20, 600 3:36, rally cars 3:38, 3:44, 3:48, 3:53 and 4:02 |
| Chizzola → Polsa | 15.5 km, one way and uphill, from 168 to 1,283 m above the sea: Via Madrera under the rocks, Strada Castel Saiori, Saccone, Prada, the hairpins of the SP218, finish in Polsa. Autopilot: V10 car 6:32, V10 Simulation 7:21, endurance car 7:18, GT car 8:14, 500 8:30, rally cars 8:05, 8:14, 8:29, 8:39 and 9:34, 600 8:47 |
| Trento → Monte Bondone | 17.4 km, one way and uphill, from 308 to 1,651 m above the sea: the SP85 from Montevideo below Sardagna through Sardagna, Candriai, Vaneze and Norge, forty hairpins, finish at the top in Vason. Start, finish and the two sector lines stand where the real hill climb has them. Autopilot: V10 car 8:32, V10 Simulation 9:31, endurance car 9:26, GT car 10:30, 500 10:46, rally cars 10:09, 10:19, 10:46, 10:47 and 12:03, 600 11:05 |
| Avio → Pra da Stua | 11.4 km, one way and uphill, from 159 to 1,054 m above the sea: Via Valle dei Molini along the Aviana, the bridge, the road under the hanging cliff, the hairpins above Piazzo, finish beside the dam of the lake. Autopilot: V10 car 4:47, V10 Simulation 5:21, endurance car 5:22, GT car 6:05, rally cars 5:59, 6:06, 6:18, 6:25 and 7:06, 500 6:26, 600 6:38 |
| Rovereto → Patone | 5.8 km, one way and uphill, from 177 to 601 m above the sea: start on the bridge over the Adige at Borgo Sacco, Cornalè, the bridge over the motorway, the roundabout and the road to Isera, Reviano and Folaso with five hairpins in the vineyards, finish in the square of Patone. Autopilot: V10 car 2:12, V10 Simulation 2:25, endurance car 2:29, GT car 2:50, rally cars 2:48, 2:52, 2:55, 3:02 and 3:20, 500 2:58, 600 3:05 |
| Villa Lagarina → Lago di Cei | 11.8 km, one way and uphill, from 194 to 923 m above the sea, 946 m at the highest point: start between the two football grounds of Villa Lagarina, the narrow street of Molini, Pedersano, seven tight hairpins and a short tunnel in the rock on the way to Castellano, then fast bends through meadows and wood, finish on the shore of the lake. Autopilot: V10 car 4:21, V10 Simulation 4:53, endurance car 4:56, GT car 5:39, rally cars 5:38, 5:46, 5:53, 6:04 and 6:39, 500 5:54, 600 6:07 |

| Mode | What it does |
|---|---|
| Free drive | No clock. Eighteen places on the map to start from; keys 1–9 jump to nine places of the same road |
| Time attack | One of the eight routes, chosen in a carousel (arrow keys, gamepad, mouse wheel, a drag, or its arrows and dots), standing start, three sectors, best time saved, against the ghost of the autopilot, of your best run, or of nobody |
| Just watch the autopilot drive it (in Time attack) | The autopilot drives, TV cameras follow |

**Vehicle** in the bar goes through all cars and motorbikes; a click on its name opens the garage. Each type of vehicle has its own best times and its own ghost. A new type is one more entry in `js/game/vehicles.js`. The address also accepts `?vehicle=lm` (endurance car), `gt` (GT car), `rally`, `tremalzo`, `pasubio`, `zugna` and `marmolada` (rally cars), `gp` (500), `bike` (600) and `sim` (V10 Simulation).

The **V10 Simulation** is a single-seater of 2005, as close to the real ones as public figures allow: tyres that lose grip with load, cold, heat and wear, carbon brakes that can lock a wheel, downforce that changes with the height of the car, fuel that burns off. Its electronics are those the real cars had until 2008: traction control, control of the engine's braking, automatic gears. Nothing steers or brakes for the driver. It starts with full traction control, the other vehicles with the light one. What no team has published is an estimate: springs and dampers, heat and wear of the tyres. It also takes a steering wheel with pedals, so far tested only with a made-up one; browsers offer no force feedback. Its best times stay on the player's computer: it has no rankings, and in a group its driver gets a race car.

The endurance car "Adamello R4" has the figures of the closed cars of 1991: a rotary engine with four rotors, 690 hp at 9,000 rpm, five gears, 830 kg without driver and fuel, 0–200 km/h in 6.3 s, 200 to 60 km/h in 52 m, about 320 km/h. It has less grip than the V10 car and slides more gently. When the throttle closes, flames come out of its exhaust. Its headlights are on in rain and at night.

The GT car "Carega GT" has the figures of a customer racing car of around 2019: a 4.0 litre flat six behind the rear axle, 530 hp at 8,500 rpm, six gears changed with paddles, 1,250 kg without driver and fuel, 0–200 km/h in 9.6 s, 200 to 60 km/h in 66 m, about 285 km/h. Its downforce is 1,000 kg at 230 km/h, a published figure of a track car of this kind; the drag is an estimate. It has headlights too.

The rally car "Baldo Turbo 4" has the figures of the four-wheel-drive cars that won rallies around 1990: a two litre turbo four, 300 hp, six short gears with straight teeth, 1,100 kg without crew and fuel, 0–100 km/h in 4.5 s, 0–200 km/h in 21.2 s, 200 to 60 km/h in 85 m, about 215 km/h. It has less grip than the other cars. Below about 30 km/h its front wheels turn further, for tight bends. After lifting off, the anti-lag bangs in the exhaust, ever more rarely, down to 4,000 rpm. Driver and co-driver sit in it, and its handbrake (Space) is the upright lever with the red grip between them. It has headlights too.

The rally car "Tremalzo R5" has the figures of the second rally category since 2013, in its form for tarmac: a turbocharged 1.6 litre four behind a 32 mm restrictor, 285 hp, 420 Nm, five gears moved with a lever, 1,230 kg without crew and fuel. It drives all four wheels, and as the rules allow no differential between the axles, both always turn together. 0–100 km/h in 3.8 s, 0–200 km/h in 19.2 s, 200 to 60 km/h in 77 m, about 203 km/h: on the fast roads it is the slowest of all, on the climbs it keeps up with the motorbikes. Springs, air and the shape of the torque curve are estimates; it has more grip than such a car would really have, so that it stops and turns in well. Its springs are softer than those of the GT car, so it leans more, and it slides up to fifteen degrees when you stay on the throttle and the key. All four rally cars have a handbrake (Space), which no other vehicle has: that locks the rear wheels and lets go of their drive, so the nose turns into the hairpin. Let go and open the throttle, and the four wheels pull the car to where its nose points: as long as you steer into the bend, the nose goes on turning, and the car takes the bend tighter and comes straight bit by bit; let go of the steering, and it comes straight at once. A short pull is enough: 0.3 seconds just before the bend; the steering wheel stays where you hold it. While the car is sideways after that, the automatic gearbox stays in a low gear and keeps the revs high, up to the limiter. You sit on the left; with the throttle closed you hear the turbo run down and the exhaust bang.

The rally cars "Pasubio R1" and "Zugna R1" have the figures of the highest class, in its form for tarmac. Both have a 1.6 litre turbo four, five gears moved with a lever, four driven wheels without a differential between the axles, and large wings. The Pasubio is such a car of 2022 to 2024: 380 hp and 450 Nm behind a 36 mm restrictor, 1,260 kg, and an electric motor of 100 kW (134 hp). In the game the motor helps whenever the throttle is wide open, a full charge lasts about 4.6 seconds, and the brakes fill it again with up to 60 kW; the blue bar BATT shows what is left. The Zugna is such a car since 2025: no electric motor, a 35 mm restrictor, 370 hp, 430 Nm, 1,180 kg. 0–100 km/h in 2.6 s (Pasubio, with the motor) and 3.2 s (Zugna), 0–200 km/h in 12.8 and 14.6 s, both about 200 km/h. Up the mountain roads they are 1.5 to 2.3 seconds per kilometre faster than the Tremalzo; between real cars of the two classes it has been 1.4 to 2.4 on tarmac. On the fast roads the gears end at the same speed, so there they gain less. How much charge the motor has and when it helps are rules of the game (the real driver chooses between settings before the stage); downforce, springs, the weight on each axle and the shape of the torque curves are estimates, and the grip is as generous as that of the Tremalzo.

The rally car "Marmolada 4" has the figures of the fastest short cars of Group B in 1985 and 1986: a 2.1 litre turbo five in front of the axle, 476 hp and 480 Nm, six gears, four-wheel drive, 1,090 kg without crew and fuel, only 2.20 m between the axles. 0–100 km/h in 2.9 s, 0–200 km/h in 9.9 s, 200 to 60 km/h in 84 m, about 230 km/h. Below 4,000 rpm the large turbo takes its time, then everything comes at once. Its body follows photographs of such a car: the nose like a ramp with six lamps, the wide arches with their black edges, the scoops in front of the rear wheels, the radiators in the tail, the big wing. Its livery, Ghiacciaio, is invented: the ridge of the Marmolada in the colours of its glacier. Grip, springs and the time the turbo needs are estimates. Space pulls the handbrake.

The 500 "Brenta 500" has the figures of the last two-stroke GP bikes: a V4, 177 hp, 130 kg, nearly all of its power above 10,000 rpm, 0–200 km/h in 8.1 s, 200 to 60 km/h in 119 m, about 310 km/h.

The 600 "Paganella 600" has the figures of a real racing 600: four cylinders, 119 hp, 193 kg, 0–200 km/h in 9.7 s, 200 to 60 km/h in 126 m, about 260 km/h. On both motorbikes ← → decide how far they lean, and the lean makes the turn. The game holds them upright, because keys cannot do that, but it never steers: without a key they go straight on. With traction control off the front wheel comes up.

The race cars: eight cars of one V10-era shape (4.63 m long, 1.80 m wide, wheelbase 3.10 m), each with its own livery and a slightly different engine (936 to 965 hp, a little more pull at low or at high revs). Over a lap they are within a tenth of a second. Changed during a time attack, the new car comes with the restart. The address also accepts `?car=trento`; the names are in `js/car/cars.js`.

**Weather** in the bar, also during a pause: Sunny (the default), Rainy, Rainy night (neon signs, light strips on the barriers, holograms). At night the road is lit by street lamps; the V10 cars and the motorbikes have no headlights. Grip is the same in all three, so best laps and the ghost are shared. The address also accepts `?weather=0`, `1` or `2`.

## Controls

| Key | Action | Gamepad |
|---|---|---|
| ↑ ↓ ← → or W A S D | Drive | Triggers, left stick |
| E or . / Q or , | Gear up / down | RB / LB |
| Space | Handbrake, only in the rally cars | A |
| C | Camera: front (the default; the front wing on the V10 car), chase, far chase, above the driver, cockpit, TV | Y |
| R | Back on track; hold to restart | Back |
| B | Look back | B |
| T / G | Traction control / automatic gears | |
| V | Weather: sunny, rainy, rainy night | |
| L | Afternoon, golden hour, morning (the rainy night has its own sky) | |
| H / F | Hide display / full screen | |
| Esc or P, or the Esc button at the top right | Pause | Start |

The game adjusts its sharpness by itself: lower when pictures come late (other programs running, or a hot computer), full again about a minute after that. If it is still not smooth: Settings and controls → Picture quality → Fast.

Cars and motorbikes help with grip, brakes and wheelspin. They never steer for the driver.

## What is real and what is invented

- **Real:** the streets, the height of the ground, the outline and height of 7,670 buildings, the position of 39,000 trees, the mountains, the river.
- **Modelled by hand:** 31 landmarks such as the cathedral, Torre Civica, Neptune fountain, Buonconsiglio castle, Torre Vanga, Santa Maria Maggiore. Many window layouts and façade details are guesses.
- **Invented:** 124 of the street poles near the lap, ordinary façades, shops, parked cars, spectators, advertising, the eight racing teams, the endurance car "Adamello R4", the GT car "Carega GT", the rally cars "Baldo Turbo 4", "Tremalzo R5", "Pasubio R1", "Zugna R1" and "Marmolada 4" with their crews and liveries, the motorbikes "Brenta 500" and "Paganella 600", their riders. The figures of the engines, weights and sizes are those of real vehicles of each class. No real makers or sponsors are used.
- **Rovereto → Trento:** real are the road, the heights of ground and mountains, 11,500 houses, 62,000 trees, the rows of the vineyards and orchards, the bridges, the speed limits. Castel Beseno is built from the province's laser scan, Castel Pietra and the dome of the MART by hand from measured corners. Façades, people, parked cars, stands and 490 street poles are invented.
- **Gardesana → Torbole:** real are the road with its tunnels and open galleries, the cliffs and heights, the shore, about 1,700 houses, 31,000 trees and the rows of the vineyards. Façades, people, parked cars, stands, the 74 windsurfers and the 18 boats are invented. The province's scans end at the border with Lombardy; behind it the ground has the colours of the satellite picture.
- **Chizzola → Polsa:** real are the road with its bends and gradients, up to 16 %, the slopes and rocks, 4,447 houses, 61,000 trees and the rows of the vineyards. The road is a little wider than the real one, and some hairpins open outwards so that a race car gets round them. Façades, people, parked cars and stands are invented.
- **Trento → Monte Bondone:** real are the road with its bends and gradients, the slopes and rocks, 10,800 houses with Trento in the valley below, 66,000 trees and the rows of the vineyards. The castle, the cathedral and the cable car to Sardagna are the models of the lap. The road is a little wider than the real one, and some hairpins open outwards so that a race car gets round them. Façades, people, parked cars and stands are invented.
- **Avio → Pra da Stua:** real are the road with its bends and gradients, up to 16.5 %, the bridge over the Aviana, the slopes and cliffs, the lake, the dam with its measured shape, 1,601 houses, 61,000 trees and the rows of the vineyards. In two places the rock hangs over the road: there the heights show the rock, and the road is drawn as a straight ramp. The road is a little wider than the real one, and some hairpins open outwards so that a race car gets round them. Façades, people, parked cars and stands are invented.
- **Rovereto → Patone:** real are the road with its bends and gradients, up to 11.7 %, the two bridges, the Adige, the motorway, the slopes, 6,700 houses, 19,000 trees and the rows of the vineyards. The road is a little wider than the real one, and the hairpins open outwards so that a race car gets round them. The last street before the square is only 4.1 m wide between the houses: four of them stand up to 1.6 m further back. The first 180 m of Via al Ponte are one-way in reality, against the direction of the race. Façades, people, parked cars and stands are invented.
- **Villa Lagarina → Lago di Cei:** real are the road with its thirteen hairpins and its gradients, up to 13 %, the three bridges over streams, the tunnel below Castellano, the slopes, the outline and the height of the lake with its two islands, 4,600 houses, 49,000 trees and the rows of the vineyards. The road is a little wider than the real one, and the hairpins open outwards so that a race car gets round them. The street through Molini is only about 4 m wide: two houses stand 1.1 and 2.6 m further back. The bed of the lake, façades, people, parked cars and stands are invented.
- **The lap** follows the requested route, with the normal road between Trento and Povo. That makes it 13.5 km.

## Tests

The server must be running. Chrome must be installed.

```bash
node tools/ui_test.mjs
```

```bash
node tools/timing_test.mjs
```

```bash
node tools/bike_test.mjs
```

```bash
KIND=lm node tools/class_test.mjs
KIND=gt node tools/class_test.mjs
KIND=rally node tools/class_test.mjs
KIND=tremalzo node tools/class_test.mjs
KIND=pasubio node tools/class_test.mjs
KIND=zugna node tools/class_test.mjs
KIND=marmolada node tools/class_test.mjs
```

```bash
node tools/sim_test.mjs .93 nowrite
```

```bash
node tools/moto_test.mjs
```

```bash
node tools/wall_test.mjs
```

```bash
node tools/audio/check.mjs
```

`ui_test` drives the menus and modes of all eight races with real key presses, mouse clicks and a made-up gamepad, three browsers at a time (`AT=2` for two; `node tools/ui_test.mjs menus mouse` runs only these tests, the names are in its first line), `timing_test` checks the lap clock and the autopilot times in the menu, and writes the autopilot's ghost lap, `bike_test` measures the motorbike (acceleration, brakes, lean, no turn without a key), rides the race with the autopilot and with a simulated player with keys, and writes its ghost (`TRACK=rovereto`, `TRACK=garda` or `TRACK=polsa` for the other three; `node tools/bike_test.mjs .93 nowrite` only checks), `class_test` does the same for the endurance car (`KIND=lm`), the GT car (`KIND=gt`), the rally cars (`KIND=rally`, `tremalzo`, `pasubio`, `zugna` or `marmolada`) and the 500 (`KIND=gp`), `moto_test` checks that the general physics of the motorbikes (`moto.js`) ride exactly like the 600 (`bike.js`) when they get its figures, `wall_test` lets drivers use the walls instead of the brakes and checks that none of them is faster than a good driver and that a time with a hard hit does not count (`TRACK=...` for the other races, `node tools/wall_test.mjs car` for one vehicle), `audio/check` measures the engine sound (clicks, loudness, the V10 chord of engine orders 2.5, 5, 7.5 and 10, the orders 2, 4 and 6 of the four-cylinder, 2.5, 5, 7.5 and 10 of the turbo five, the change between both engines, speed); it runs its parts side by side, one part alone is `node tools/audio/check.mjs tune`.

`sim_test` measures the V10 Simulation against published figures, checks that a recorded drive gives the same drive again, and lets careful and hasty players drive a race with keys and with a stick (`TRACK=...` for the other races; without `nowrite` it writes the autopilot's ghost).

`sound_test` (one browser, about a minute) checks that the sound follows the picture before and after a pause. After a break of more than 10 s (pause, hidden page, sleeping computer) the game starts the sound anew, because a browser may play the old one late.

`WEATHER=0` or `WEATHER=2` before `ui_test` runs its driving tests in sun or at night. `LIMIT=150` gives a slow or hot computer more seconds. `ui_test` needs the page without the server (`python3 serve.py`), because the server adds rows to the menu; `node tools/live_test.mjs https://dolomitesgp.com` tests the public page.

To try a changed file without touching the live game: `SWAP=js/gfx/pipeline.js=my/copy.js node tools/shot.mjs <url> …`.

`live_test` puts two real browsers into one group (`start`, `drive`, or `full` for a whole race), `online_test` tests names, sectors and rankings (`sector`, `free`, `attack`), `server_test` the server alone. All three need a running server and its address.

## Names, rankings and races with others

A Rust server (`server/`) keeps names, times and ghosts in one SQLite file and passes the places of the players of a group on. Without it the game is the same, only these parts stay hidden: the public page has none yet.

```bash
sh server/start.sh
```

It prints two addresses: one for this computer, one for the others in the same network. On another computer the browser warns once, because the certificate is made by this computer: "Advanced", then "Proceed".

- **Fair times.** The physics runs 60 times a second on every computer, and its mathematics (`js/game/exact.js`) gives the same digits in every browser. The game sends the recorded keys of a drive, not a time; `server/judge.mjs` drives them again with the same files and takes the times from that. A change of the physics needs a new number in `PHYSICS`, in `js/game/drive.js` and in `server/src/db.rs`. The rankings then start again by themselves: the server keeps the earlier times in its file as `best_1`, `best_2` …, but shows them no more, and the best times a browser has stored stop counting.
- **Walls.** A wall takes speed away, more the harder the vehicle presses against it. When walls change the speed by more than 54 km/h within about a quarter of a second, the lap or the sector does not count; in a race with others the place still does. The rule is in `js/game/wall.js`, the same for all vehicles.
- **Live.** Every browser drives its own vehicle and sends its place 30 times a second as a datagram over UDP (WebTransport). Where that is blocked, a WebSocket takes over. The others are drawn where they are now, carried on along the road from their last place (`js/net/place.js`).
- **Sectors** are in `js/world/sectors.js`, written by `tools/sectors.mjs`.

### On a VM

One VM with Debian 13 carries everything: the page, names and rankings, and the live races. Two cores, 2 GB and a disk of 20 GB are enough to begin.

1. Open the ports TCP 22, 80, 443 and UDP 443.
2. Let the name and `www.` point to the VM, without a proxy in between (at Cloudflare: "DNS only"), because the races use UDP.
3. `sh server/vm/send.sh root@<address> <name>` sends the game, builds the server there, starts it and gets the certificate. The same command brings a new version later.

To try it first without a name and without other people: `sh server/vm/private.sh root@<address>` lets only your own internet address in, then `sh server/vm/send.sh root@<address> private`. `private.sh root@<address> open` lets everybody in.

It starts again by itself after a fault or a restart, renews its certificate while races go on, and keeps 14 nightly copies of names and times. `sh server/vm/fetch.sh root@<address>` brings those copies to this computer.

## The maps: kept in the browser, sent by Cloudflare

The game keeps its data files in the browser's own storage (`js/world/files.js`), so a map is loaded only once, also in Safari. Each file is kept under its version (`js/world/versions.js`, made by `tools/pack.sh`): a changed file is loaded again, only this one. On `localhost` nothing is kept, because the tools write new files there; `http://127.0.0.1:…` behaves like the public page.

The packed maps can come from Cloudflare R2: `FAR` in `js/world/cloud.js` is the address, empty means the game's own server. If Cloudflare does not answer or gives something damaged, the own server gives the files. `sh tools/cloudflare.sh first` makes the storage there and sends all maps; later `send.sh` sends what is new.

`node tools/maps_test.mjs` tests all this without a server and without Cloudflare.

## Publish a change

Every merge into `main` goes public by itself: GitHub runs the tests (`.github/workflows/test.yml`), sends new maps to Cloudflare and the game to the VM (`publish.yml`), and looks at https://dolomitesgp.com. A change of text files (`*.md`) alone publishes nothing.

1. Make a branch. When a big data file changed, run `sh tools/pack.sh` and commit the packed files (`assets/**/*.gz`) with `js/world/versions.js`.
2. Open a pull request. The tests take a few minutes: every vehicle on every race, the server with recorded drives, and the page of every race in a browser.
3. Merge it. The server waits until no group is driving (half an hour at most), then the new version starts. If it does not answer, the earlier one comes back by itself.

The tests with pictures, sound and two browsers (`ui_test`, `live_test`, `online_test`, `sound_test`) need a graphics card: run them on your own computer.

`sh server/vm/send.sh` still publishes from the Mac. It is needed when something in `server/vm` changes that belongs to the system (`*.service`, `setup.sh`).

**Setting it up** (once): `sh server/vm/github.sh root@<address> <public key>` lets GitHub in. Its key can only send a version and install it. The environment `production` of the repository, open only to `main`, holds the secrets: `DEPLOY_KEY` (the private key) and, for new maps, `R2_ACCOUNT`, `R2_KEY_ID`, `R2_KEY_SECRET` (an R2 key with "Object Read & Write" for the bucket `dolomitesgp-maps` only).

## Folders

| Folder | Content |
|---|---|
| `js/game` | Physics of the cars (`physics.js`; the figures of the endurance car are in `lemans.js`, those of the GT car in `gt.js`, those of the rally cars in `rally.js` (Baldo), `tremalzo.js`, `rally1.js` (Pasubio, Zugna) and `marmolada.js`), of the V10 Simulation (`sim.js`), of the 600 (`bike.js`) and of other motorbikes (`moto.js`; the figures of the 500 are in `gp500.js`), what walls cost (`wall.js`), input, cameras, steering wheel (`wheel.js`), timing, ghost, display, menu (`menu.js`), list of vehicles (`vehicles.js`) |
| `js/car` | The car: `model.js`, `cars.js` (names and engines), `liveries.js` (colours, words and numbers of each car; all share one mesh). The endurance car: `lm.js`, `cabin.js` (its inside, with other parts and labels also the one of the GT car and the driver's place of the rally cars). The GT car: `gt.js`. The rally cars: `rally.js` (Tremalzo, Pasubio, Zugna, Marmolada), `rally1.js` (colours and words of Pasubio and Zugna), `marmolada.js` (words and numbers of the Marmolada); the Baldo is built in code when it is chosen: `baldo.js` (body), `baldo-livery.js`, `baldo-fittings.js` (mirrors, handles, wipers), `baldo-cabin.js`, `baldo-crew.js`, `parts.js` (shapes they share). The motorbikes: `bike.js` (600), `gp.js` (500), `rider.js` (moves with lean, brakes and speed) |
| `js/audio` | Engine and rain sound, computed live, no recordings: `engines.js` (the figures of the V10, the four-cylinder, the two-stroke, the rotary engine and the turbo engines), `engine-dsp.js` (cylinders, valves, pipes), `voice-dsp.js` (what an overloaded microphone on the car records of it), `mixer-dsp.js` (views, street, limiter) |
| `js/gfx` | Light, shadows, sky, reflections, sharpening, surfaces; `rain.js` (falling rain, splashes, glow around lamps), `night.js` (map of all coloured lights), `under.js` (how each vehicle darkens the road under it) |
| `js/net` | Names, rankings, recorded drives (`api.js`), the live connection (`live.js`), places (`place.js`), the other vehicles (`crew.js`), and what the game does with them (`online.js`) |
| `server` | The server: `main.rs` (web, UDP, files), `db.rs` (all SQL), `live.rs` (groups), `h3.rs` (WebTransport), `judge.mjs` (drives a recorded drive again) |
| `js/world` | City, landmarks, trees, people, parked cars; `neon.js` (signs, light strips, holograms, flying traffic) |
| `assets` | Finished data the game loads |
| `tools` | Tests, and the scripts that build `assets` |
| `data`, `raw`, `dev` | Source data (1.8 GB) and pages that show single parts. Not on GitHub, the game does not need them |

To rebuild `assets` from the source data, run in this order:

1. `build_profile`, `build_ground`, `build_mesh`, `build_ground_tex`
2. `node tools/replaces.mjs`
3. `build_city` (runs `node tools/fix_double_walls.mjs` at its end: removes walls that lie on top of each other and flicker, puts open roofs on posts), `build_line`, `build_marks`
4. `build_far`, `build_trees`, `build_leaves`
5. `build_street`, `build_acoustic`, then with the server running `node tools/build_poles.mjs` (street poles for the dark gaps) and `node tools/place_stands.mjs` (moves every grandstand behind the barrier)
6. `build_cams`, with the server running: it looks at the car through 1,248 possible TV cameras in the real scene and keeps the best 75

The road from Rovereto to Trento has its own scripts in `tools/stage`, its own source data (`raw/rovereto`, `data/rovereto`) and its own files in `assets/rovereto`. Order: `route`, `line`, `shift`, `line`, `profile`, `ground`, `walls`, `valley`, `castle_get`, `castles`, `ground_tex`, `raceline`, `marks`, `city`, `rural`, `rows`, `trees`, `street`, `over`, `acoustic`, `cams`; after them `python3 tools/stage/inside.py` checks that no house, tree, car, person or stand is between the barriers, and `TRACK=rovereto node tools/stage/run.mjs .93` drives the whole road, checks clock, walls and finish, and writes the ghost. When `track.json` is written again, run `rural` again.

The lake road works the same way: scripts in `tools/garda`, source data in `raw/garda` and `data/garda`, files in `assets/garda`. Order: `get`, `merge`, `lake`, `line`, `shift`, `line`, `profile`, `ground`, `valley`, `ground_tex`, `raceline`, `marks`, `city`, `rural`, `trees`, `rows`, `street`, `cams`, `acoustic`, `sails`; after them `python3 tools/stage/inside.py assets/garda/ data/garda/` and `TRACK=garda node tools/garda/run.mjs .93`. Its heights count from 65 m above the sea, those of the lap and of the road from Rovereto from 190 m.

The climb to Polsa has its scripts in `tools/polsa`, source data in `raw/polsa` and `data/polsa`, files in `assets/polsa`. Order: `get`, `merge`, `line`, `shift`, `line`, `profile`, `ground`, `valley`, `ground_tex`, `raceline`, `marks`, `city`, `rural`, `trees`, `rows`, `street`, `cams`, `acoustic`; after them `python3 tools/stage/inside.py assets/polsa/ data/polsa/`, `TRACK=polsa node tools/garda/run.mjs .93` and the ghosts of the other vehicles. `holo.py` finds the places of the holograms. Its heights count from 150 m above the sea. `tools/menu_map.py` draws the map of the free drive page from the data of all races.

The climb to Monte Bondone has its scripts in `tools/bondone`, source data in `raw/bondone` and `data/bondone`, files in `assets/bondone`. Order: `get osm`, `route`, `get` for the rest, then as for Polsa from `merge` on, with `TRACK=bondone`. Its heights count from 190 m above the sea, as on the lap.

The climb to Pra da Stua has its scripts in `tools/stua`, source data in `raw/stua` and `data/stua`, files in `assets/stua`. Once: `get osm`, `route`, `get` for the rest, `merge`, `line`, `shift`, `line`. Then `sh tools/stua/build.sh` builds everything from `profile` to `inside.py` in about a minute, steps that do not need each other at the same time; the ghosts as for Polsa, with `TRACK=stua`. Its heights count from 130 m above the sea. `dam.py` measures the dam for `js/world/landmarks/diga.js`. `menu_map.py` made the map of the free drive page longer to the south.

The climb to Patone has its scripts in `tools/patone`, source data in `raw/patone` and `data/patone`, files in `assets/patone`. It is built like the climb to Pra da Stua, with `sh tools/patone/build.sh` and `TRACK=patone`, and its heights count from 130 m above the sea too. On the two bridges the heights come from the surface model, because the ground model shows the river and the motorway below. `menu_map.py` only prints the road and its places for `js/game/menu.js`: the map already showed them.

The climb to the Lago di Cei has its scripts in `tools/cei`, source data in `raw/cei` and `data/cei`, files in `assets/cei`. It is built like the climb to Patone, with `sh tools/cei/build.sh` and `TRACK=cei`, and its heights count from 130 m above the sea too. Three things are not on the map and were read from the measured heights (`line.py`, `profile.py`): a bridge in the second hairpin, a tunnel of 25 m through a spur of rock, and 90 m of road above the lake that the map draws on the next terrace. `lake.py` holds the outline and the level of the lake and makes its bed, because the heights show the surface of the water. `get.py` takes the tiles that the climb to Patone has already loaded from `raw/patone`.

The vehicles are modelled in Python and need no source data: `python3 tools/car/bake.py` (V10 car), `python3 tools/lm/bake.py` and `python3 tools/lm/cabin_bake.py` (endurance car and its inside), `python3 tools/gt/bake.py` and `python3 tools/lm/cabin_bake.py --gt` (GT car and its inside), `python3 tools/rally/bake.py` and `python3 tools/lm/cabin_bake.py --rally` (rally car Tremalzo and its driver; with `pasubio` or `zugna` at the end the two larger ones, whose shapes are in `tools/rally1`, with `marmolada` the Marmolada 4, `tools/marmolada`), `python3 tools/bike/bake.py` (600), `python3 tools/gp/bake.py` (500), `python3 tools/rider/build.py` (their rider). They write to `assets/car`. The rally car Baldo has no such file: `js/car/baldo.js` builds it in the browser. `node tools/menu_pics.mjs lm gt rally tremalzo pasubio zugna marmolada gp` takes the pictures of the time attack page again. After a change of a shape, `node tools/under.mjs` (with the page running, `GAME=http://localhost:8797/`) computes anew how each vehicle darkens the road under it (`assets/under.bin`).

Two scripts to leave alone:

- `build_track.py`: the lap's centre line is frozen in `data/centerline.npz`.
- `tools/people/build.py` without figure names: it would replace the checked spectators in `assets/people.bin` with unchecked ones. Their source is in `data/people`.

## Licence

The code of the game is available under the [MIT licence](LICENSE). The files in `assets` that are made from map data, photos and ground heights keep the licences listed under Credits.

## Credits

- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The map-based files in `assets` (streets, buildings, trees, street furniture) are available under the same licence, the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/).
- Aerial photo: Ortofoto Digitale 2015 - PAT, and ground heights: LiDAR PAT 2014. Author and owner: Ufficio Sistemi Informativi – Servizio Geologico (Provincia Autonoma di Trento), [CC BY 2.5 IT](https://creativecommons.org/licenses/by/2.5/it/). The photo was cropped, recoloured and compressed, the heights were turned into 3D models for the game.
- Mountain heights: [Mapterhorn](https://mapterhorn.com/attribution), which includes LiDAR data of the Provincia Autonoma di Trento (CC BY 2.5 IT)
- Mountain colours: [Sentinel-2 cloudless 2016](https://cloudless.eox.at) by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), recoloured
- three.js, MIT licence (`vendor/three.LICENSE`)
