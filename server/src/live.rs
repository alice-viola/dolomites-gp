//! Live groups: up to eight players on one road. Every browser moves its own vehicle and sends its place 30 times a second; the server passes the places on, gives the start signal and keeps the order.
//! Messages are JSON on a safe stream; places and the clock are datagrams (WebTransport), or binary messages where UDP is blocked (WebSocket).
use crate::{db::Db, h3};
use axum::extract::ws::{Message, WebSocket};
use bytes::Bytes;
use futures_util::{SinkExt, StreamExt};
use serde_json::{json, Value};
use std::{collections::HashMap, sync::{atomic::{AtomicU64, Ordering::Relaxed}, Arc, Mutex}, time::{Duration, Instant}};
use tokio::{io::AsyncWriteExt, sync::mpsc};

pub const SEATS: usize = 8;
const POS: usize = 32; // bytes of one place, see js/net/place.js. The server only reads the first four, the time
const RACES: [&str; 8] = ["lap", "rovereto", "garda", "polsa", "bondone", "stua", "patone", "cei"];
const KINDS: [&str; 10] = ["car", "lm", "gt", "rally", "tremalzo", "pasubio", "zugna", "marmolada", "bike", "gp"];
const SETS: [&str; 6] = ["all", "car", "lm", "gt", "rally", "bikes"]; // which vehicles a group allows
const WORDS: [&str; 16] = ["duomo", "adige", "povo", "fersina", "bondone", "paganella", "stivo", "calisio", "marzola", "vigolana", "ledro", "torbole", "arco", "beseno", "polsa", "brione"];
const AWAY: Duration = Duration::from_secs(45); // a seat is kept that long: a page that loads another road comes back
const LATE: Duration = Duration::from_secs(120); // after the first one has finished

enum Bin {
    Datagram(quinn::Connection, Vec<u8>),
    Socket(mpsc::Sender<Bytes>),
}
struct Out {
    link: u64,
    text: mpsc::Sender<String>,
    bin: Bin,
}
impl Out {
    fn bin(&self, b: &Bytes) {
        match &self.bin {
            Bin::Datagram(c, id) => {
                let mut v = Vec::with_capacity(id.len() + b.len());
                v.extend_from_slice(id);
                v.extend_from_slice(b);
                let _ = c.send_datagram(v.into());
            }
            Bin::Socket(s) => {
                let _ = s.try_send(b.clone()); // a slow line misses places, it does not collect them
            }
        }
    }
}
struct Member {
    player: i64,
    name: String,
    kind: String,
    vehicle: String,
    ready: bool,  // has chosen
    loaded: bool, // has the road of the group on screen
    out: Option<Out>,
    left: Instant,
    pos: Option<[u8; POS]>,
    last: u32, // time of the newest place
    racing: bool,
    us: Option<i64>,
    lost: bool,
}
#[derive(PartialEq, Clone, Copy)]
enum Phase {
    Open,
    Race,
    Result,
}
struct State {
    seats: [Option<Member>; SEATS],
    host: usize,
    mode: String, // "race" or "drive"
    race: String,
    kinds: String,
    rounds: i64,
    weather: i64,
    sky: i64,
    public: bool,
    phase: Phase,
    first: Option<Instant>, // when the first one finished
    began: Instant,
    go: Option<(u32, u32, Vec<usize>)>,
}
pub struct Room {
    code: String,
    st: Mutex<State>,
}
pub struct Hub {
    pub db: Arc<Db>,
    born: Instant,
    rooms: Mutex<HashMap<String, Arc<Room>>>,
    links: AtomicU64,
    pub players: AtomicU64,
}
/// One connection of a player.
struct Link {
    id: u64,
    seat: Option<(Arc<Room>, usize)>,
}

fn allows(set: &str, kind: &str) -> bool {
    match set {
        "all" => true,
        "rally" => kind == "rally" || kind == "tremalzo" || kind == "pasubio" || kind == "zugna" || kind == "marmolada",
        "bikes" => kind == "bike" || kind == "gp",
        k => k == kind,
    }
}
fn pick<'a>(v: &Value, k: &str, l: &[&'a str]) -> Option<&'a str> {
    v[k].as_str().and_then(|s| l.iter().find(|x| **x == s).copied())
}
fn random(n: u64) -> u64 {
    let mut b = [0u8; 8];
    ring::rand::SecureRandom::fill(&ring::rand::SystemRandom::new(), &mut b).expect("random numbers");
    u64::from_le_bytes(b) % n
}

impl State {
    fn say(&self, s: &str) {
        for m in self.seats.iter().flatten() {
            if let Some(o) = &m.out {
                let _ = o.text.try_send(s.to_string());
            }
        }
    }
    fn view(&self, code: &str) -> Value {
        let phase = match self.phase {
            Phase::Open => "open",
            Phase::Race => "race",
            Phase::Result => "result",
        };
        let l: Vec<Value> = self.seats.iter().enumerate().filter_map(|(i, m)| m.as_ref().map(|m| json!({ "seat": i, "name": m.name, "kind": m.kind, "vehicle": m.vehicle, "ready": m.ready, "loaded": m.loaded, "here": m.out.is_some(), "racing": m.racing, "us": m.us, "lost": m.lost }))).collect();
        json!({ "t": "room", "code": code, "host": self.host, "mode": self.mode, "race": self.race, "kinds": self.kinds, "rounds": self.rounds, "weather": self.weather, "sky": self.sky, "public": self.public, "phase": phase, "members": l })
    }
    fn count(&self) -> usize {
        self.seats.iter().flatten().count()
    }
    fn options(&mut self, v: &Value) {
        if let Some(m) = pick(v, "mode", &["race", "drive"]) {
            self.mode = m.into();
        }
        if let Some(r) = pick(v, "race", &RACES) {
            if r != self.race {
                for m in self.seats.iter_mut().flatten() {
                    m.loaded = false;
                    m.pos = None;
                }
            }
            self.race = r.into();
        }
        if let Some(k) = pick(v, "kinds", &SETS) {
            self.kinds = k.into();
        }
        for (k, to, most) in [("rounds", &mut self.rounds, 5), ("weather", &mut self.weather, 2), ("sky", &mut self.sky, 2)] {
            if let Some(n) = v[k].as_i64() {
                *to = n.clamp(if k == "rounds" { 1 } else { 0 }, most);
            }
        }
        if let Some(p) = v["public"].as_bool() {
            self.public = p;
        }
        if self.race != "lap" {
            self.rounds = 1;
        }
    }
    /// The race is over when everybody has arrived, given up or gone. Returns the order.
    fn finished(&mut self) -> Option<Vec<(i64, String, i64, Option<i64>)>> {
        if self.phase != Phase::Race {
            return None;
        }
        let late = self.first.is_some_and(|t| t.elapsed() > LATE);
        for m in self.seats.iter_mut().flatten() {
            if m.racing && m.us.is_none() && (late || (m.out.is_none() && m.left.elapsed() > Duration::from_secs(20))) {
                m.lost = true;
            }
        }
        if self.seats.iter().flatten().any(|m| m.racing && m.us.is_none() && !m.lost) {
            return None;
        }
        self.phase = Phase::Result;
        self.go = None;
        let mut l: Vec<_> = self.seats.iter().flatten().filter(|m| m.racing).map(|m| (m.player, m.kind.clone(), 0i64, m.us)).collect();
        l.sort_by_key(|x| x.3.unwrap_or(i64::MAX));
        for (i, x) in l.iter_mut().enumerate() {
            x.2 = i as i64 + 1;
        }
        Some(l)
    }
}

impl Hub {
    pub fn new(db: Arc<Db>) -> Arc<Self> {
        Arc::new(Hub { db, born: Instant::now(), rooms: Default::default(), links: AtomicU64::new(1), players: AtomicU64::new(0) })
    }
    fn ms(&self) -> u32 {
        self.born.elapsed().as_millis() as u32
    }
    /// Groups that anybody may join.
    pub fn open(&self) -> Vec<Value> {
        let l: Vec<_> = self.rooms.lock().unwrap().values().cloned().collect();
        l.iter().filter_map(|r| {
            let s = r.st.lock().unwrap();
            let host = s.seats[s.host].as_ref()?;
            (s.public && s.count() < SEATS && s.seats.iter().flatten().any(|m| m.out.is_some())).then(|| json!({ "code": r.code, "host": host.name, "mode": s.mode, "race": s.race, "kinds": s.kinds, "rounds": s.rounds, "players": s.count(), "seats": SEATS, "racing": s.phase == Phase::Race }))
        }).take(20).collect()
    }
    /// Groups that a restart of the server would disturb, also the private ones: in a race, or driving together. server/vm/install.sh waits for them.
    pub fn busy(&self) -> usize {
        let l: Vec<_> = self.rooms.lock().unwrap().values().cloned().collect();
        l.iter().filter(|r| {
            let s = r.st.lock().unwrap();
            let n = s.seats.iter().flatten().filter(|m| m.out.is_some()).count();
            n > 0 && s.phase == Phase::Race || n > 1 && s.mode == "drive"
        }).count()
    }
    fn make(self: &Arc<Self>, v: &Value) -> Option<Arc<Room>> {
        let mut m = self.rooms.lock().unwrap();
        if m.len() >= 400 {
            return None;
        }
        let code = loop {
            let c = format!("{}-{}", WORDS[random(16) as usize], 100 + random(900));
            if !m.contains_key(&c) {
                break c;
            }
        };
        let mut s = State { seats: Default::default(), host: 0, mode: "race".into(), race: "lap".into(), kinds: "all".into(), rounds: 1, weather: 0, sky: 0, public: false, phase: Phase::Open, first: None, began: Instant::now(), go: None };
        s.options(v);
        let r = Arc::new(Room { code: code.clone(), st: Mutex::new(s) });
        m.insert(code, r.clone());
        drop(m);
        tokio::spawn(run(self.clone(), r.clone()));
        Some(r)
    }
    /// A message from a player. Err: said to the player, and the connection ends.
    async fn hear(self: &Arc<Self>, l: &mut Link, text: &str, out: &mut Option<Out>) -> Result<(), &'static str> {
        let v: Value = serde_json::from_str(text).map_err(|_| "This message cannot be read.")?;
        let t = v["t"].as_str().unwrap_or("");
        if t == "hi" {
            if l.seat.is_some() {
                return Ok(());
            }
            let p = self.db.player(&crate::hash(v["key"].as_str().unwrap_or(""))).await.map_err(|_| "The server has a problem with its data.")?.ok_or("Please choose a name first.")?;
            let room = match v["group"].as_str() {
                Some(c) => self.rooms.lock().unwrap().get(c).cloned().ok_or("This group does not exist any more.")?,
                None => self.make(&v["make"]).ok_or("Too many groups at the moment.")?,
            };
            let kind = pick(&v["me"], "kind", &KINDS).unwrap_or("car");
            let vehicle: String = v["me"]["vehicle"].as_str().unwrap_or("").chars().take(20).collect();
            let mut s = room.st.lock().unwrap();
            let seat = match s.seats.iter().position(|m| m.as_ref().is_some_and(|m| m.player == p.id)) {
                Some(i) => i, // back after a reload, or from another window: the new connection counts
                None => {
                    let i = s.seats.iter().position(|m| m.is_none()).ok_or("This group is full.")?;
                    s.seats[i] = Some(Member { player: p.id, name: p.name.clone(), kind: kind.into(), vehicle: vehicle.clone(), ready: false, loaded: false, out: None, left: Instant::now(), pos: None, last: 0, racing: false, us: None, lost: false });
                    if s.count() == 1 {
                        s.host = i;
                    }
                    i
                }
            };
            let loaded = v["me"]["loaded"].as_str() == Some(s.race.as_str());
            let m = s.seats[seat].as_mut().unwrap();
            (m.name, m.out, m.kind, m.vehicle, m.loaded) = (p.name, out.take(), kind.into(), vehicle, loaded);
            l.seat = Some((room.clone(), seat));
            let you = json!({ "t": "you", "seat": seat, "code": room.code, "now": self.ms() }).to_string();
            let _ = s.seats[seat].as_ref().unwrap().out.as_ref().unwrap().text.try_send(you);
            s.say(&s.view(&room.code).to_string());
            return Ok(());
        }
        let Some((room, seat)) = l.seat.clone() else { return Err("Please say hello first.") };
        let mut places = None;
        {
            let mut s = room.st.lock().unwrap();
            if s.seats[seat].as_ref().and_then(|m| m.out.as_ref()).map(|o| o.link) != Some(l.id) {
                return Err("You joined from another window.");
            }
            let host = s.host == seat;
            match t {
                "me" => {
                    let set = s.kinds.clone();
                    let race = s.race.clone();
                    let m = s.seats[seat].as_mut().unwrap();
                    if let Some(k) = pick(&v, "kind", &KINDS) {
                        if allows(&set, k) {
                            m.kind = k.into();
                            m.vehicle = v["vehicle"].as_str().unwrap_or("").chars().take(20).collect();
                        }
                    }
                    if let Some(r) = v["ready"].as_bool() {
                        m.ready = r;
                    }
                    if let Some(r) = v["loaded"].as_str() {
                        m.loaded = r == race;
                    }
                }
                "set" if host && s.phase != Phase::Race => {
                    s.options(&v);
                    s.phase = Phase::Open;
                }
                "start" if host && s.phase != Phase::Race && s.mode == "race" => {
                    let set = s.kinds.clone();
                    let grid: Vec<usize> = {
                        // in the order of the last result; the first time, and for new ones, in the order of the seats
                        let mut g: Vec<(i64, usize)> = s.seats.iter().enumerate().filter_map(|(i, m)| m.as_ref().filter(|m| m.loaded && m.out.is_some() && allows(&set, &m.kind)).map(|m| (if m.racing { m.us.unwrap_or(i64::MAX - 1) } else { i64::MAX }, i))).collect();
                        g.sort();
                        g.into_iter().map(|x| x.1).collect()
                    };
                    if grid.is_empty() {
                        return Ok(());
                    }
                    for (i, m) in s.seats.iter_mut().enumerate() {
                        if let Some(m) = m {
                            (m.racing, m.us, m.lost, m.pos) = (grid.contains(&i), None, false, None);
                        }
                    }
                    let at = self.ms() + 2500;
                    let go = at + 4600 + random(1100) as u32;
                    (s.phase, s.first, s.began) = (Phase::Race, None, Instant::now());
                    s.say(&s.view(&room.code).to_string());
                    s.say(&json!({ "t": "go", "at": at, "out": go, "grid": grid }).to_string());
                    s.go = Some((at, go, grid));
                    return Ok(());
                }
                "done" if s.phase == Phase::Race => {
                    let fast = s.began.elapsed().as_micros() as i64 + 3_000_000;
                    let m = s.seats[seat].as_mut().unwrap();
                    if m.racing && m.us.is_none() {
                        match v["us"].as_i64() {
                            Some(us) if us > 20_000_000 && us < fast => m.us = Some(us),
                            _ => m.lost = true,
                        }
                        if m.us.is_some() && s.first.is_none() {
                            s.first = Some(Instant::now());
                        }
                    }
                }
                "kick" if host => {
                    if let Some(i) = v["seat"].as_u64().map(|i| i as usize).filter(|i| *i < SEATS && *i != seat) {
                        if let Some(o) = s.seats[i].take().and_then(|m| m.out) {
                            let _ = o.text.try_send(json!({ "t": "end", "text": "The host has closed your place." }).to_string());
                        }
                    }
                }
                "bye" => {
                    leave(&mut s, seat);
                    l.seat = None;
                }
                _ => return Ok(()),
            }
            if let Some(p) = s.finished() {
                places = Some((s.race.clone(), p));
            }
            s.say(&s.view(&room.code).to_string());
        }
        if let Some((race, p)) = places {
            let _ = self.db.add_places(&race, &p).await;
        }
        Ok(())
    }
    /// A datagram: 1 = the clock, 2 = my place.
    fn feel(&self, l: &Link, b: &[u8]) -> Option<Bytes> {
        match b.first()? {
            1 if b.len() == 5 => {
                let mut o = b.to_vec();
                o.extend_from_slice(&self.ms().to_le_bytes());
                return Some(o.into());
            }
            2 if b.len() == 1 + POS => {
                let (room, seat) = l.seat.as_ref()?;
                let mut s = room.st.lock().unwrap();
                let m = s.seats[*seat].as_mut()?;
                if m.out.as_ref()?.link == l.id {
                    // datagrams may overtake each other: only a newer place counts
                    let t = u32::from_le_bytes(b[1..5].try_into().unwrap());
                    if t > m.last && t < self.ms() + 1000 {
                        m.last = t;
                        m.pos = Some(b[1..].try_into().unwrap());
                    }
                }
            }
            _ => {}
        }
        None
    }
    fn gone(&self, l: &Link) {
        self.players.fetch_sub(1, Relaxed);
        if let Some((room, seat)) = &l.seat {
            let mut s = room.st.lock().unwrap();
            if let Some(m) = s.seats[*seat].as_mut().filter(|m| m.out.as_ref().is_some_and(|o| o.link == l.id)) {
                (m.out, m.left, m.pos, m.loaded) = (None, Instant::now(), None, false);
                pass_on(&mut s);
                s.say(&s.view(&room.code).to_string());
            }
        }
    }
    fn link(&self) -> Link {
        self.players.fetch_add(1, Relaxed);
        Link { id: self.links.fetch_add(1, Relaxed), seat: None }
    }

    pub async fn quic(self: Arc<Self>, c: quinn::Connection) {
        let Some(mut x) = h3::accept(c).await else { return };
        let mut l = self.link();
        let (text, mut said) = mpsc::channel::<String>(256);
        let mut out = Some(Out { link: l.id, text, bin: Bin::Datagram(x.conn.clone(), x.id.clone()) });
        let (mut buf, mut part) = (Vec::<u8>::new(), [0u8; 4096]);
        'all: loop {
            tokio::select! {
                d = x.conn.read_datagram() => { let Ok(d) = d else { break }; if let Some(b) = x.body(d) { if let Some(a) = self.feel(&l, &b) { x.send(&a); } } }
                m = said.recv() => { let Some(m) = m else { break }; if send(&mut x.tx, &m).await.is_none() { break; } }
                n = x.rx.read(&mut part) => {
                    let Ok(Some(n)) = n else { break };
                    buf.extend_from_slice(&part[..n]);
                    // messages: four bytes with the length, then the text
                    while buf.len() >= 4 {
                        let n = u32::from_le_bytes(buf[..4].try_into().unwrap()) as usize;
                        if n > 8192 { break 'all; }
                        if buf.len() < 4 + n { break; }
                        let t = String::from_utf8_lossy(&buf[4..4 + n]).into_owned();
                        buf.drain(..4 + n);
                        if let Err(e) = self.hear(&mut l, &t, &mut out).await { let _ = send(&mut x.tx, &json!({ "t": "end", "text": e }).to_string()).await; let _ = x.tx.finish(); tokio::time::sleep(Duration::from_millis(300)).await; break 'all; }
                    }
                }
            }
        }
        self.gone(&l);
    }
    pub async fn socket(self: Arc<Self>, w: WebSocket) {
        let mut l = self.link();
        let (mut tx, mut rx) = w.split();
        let (text, mut said) = mpsc::channel::<String>(256);
        let (bin, mut seen) = mpsc::channel::<Bytes>(4);
        let mut out = Some(Out { link: l.id, text, bin: Bin::Socket(bin) });
        loop {
            let m = tokio::select! {
                b = seen.recv() => match b { Some(b) => Message::Binary(b), None => { seen.close(); continue_text(&mut said).await } },
                t = said.recv() => { let Some(t) = t else { break }; Message::Text(t.into()) }
                m = tokio::time::timeout(Duration::from_secs(20), rx.next()) => match m {
                    Ok(Some(Ok(Message::Text(t)))) => match self.hear(&mut l, &t, &mut out).await { Ok(()) => continue, Err(e) => { let _ = tx.send(Message::Text(json!({ "t": "end", "text": e }).to_string().into())).await; break } },
                    Ok(Some(Ok(Message::Binary(b)))) => match self.feel(&l, &b) { Some(a) => Message::Binary(a), None => continue },
                    Ok(Some(Ok(Message::Ping(_) | Message::Pong(_)))) => continue,
                    _ => break,
                }
            };
            if tx.send(m).await.is_err() {
                break;
            }
        }
        self.gone(&l);
    }
}
async fn continue_text(said: &mut mpsc::Receiver<String>) -> Message {
    match said.recv().await {
        Some(t) => Message::Text(t.into()),
        None => Message::Close(None),
    }
}
async fn send(tx: &mut quinn::SendStream, t: &str) -> Option<()> {
    let mut b = Vec::with_capacity(4 + t.len());
    b.extend_from_slice(&(t.len() as u32).to_le_bytes());
    b.extend_from_slice(t.as_bytes());
    tx.write_all(&b).await.ok()?;
    tx.flush().await.ok()
}
fn leave(s: &mut State, seat: usize) {
    s.seats[seat] = None;
    pass_on(s);
}
/// The host is gone: the next one who is here takes over.
fn pass_on(s: &mut State) {
    let here = |m: &Option<Member>| m.as_ref().is_some_and(|m| m.out.is_some());
    if s.seats[s.host].is_none() {
        if let Some(i) = s.seats.iter().position(here).or(s.seats.iter().position(|m| m.is_some())) {
            s.host = i;
        }
    }
}
/// The life of a group: places on, 30 times a second; empty seats and the end of a race are looked at once a second.
async fn run(hub: Arc<Hub>, room: Arc<Room>) {
    let mut t = tokio::time::interval(Duration::from_micros(33_333));
    t.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
    let mut n = 0u64;
    loop {
        t.tick().await;
        n += 1;
        let mut places = None;
        {
            let mut s = room.st.lock().unwrap();
            let l: Vec<(usize, [u8; POS])> = s.seats.iter_mut().enumerate().filter_map(|(i, m)| m.as_mut().and_then(|m| m.pos.take()).map(|p| (i, p))).collect();
            if !l.is_empty() {
                for (i, m) in s.seats.iter().enumerate() {
                    let Some(o) = m.as_ref().and_then(|m| m.out.as_ref()) else { continue };
                    let mut b = vec![2u8];
                    for (k, p) in l.iter().filter(|(k, _)| *k != i) {
                        b.push(*k as u8);
                        b.extend_from_slice(p);
                    }
                    if b.len() > 1 {
                        o.bin(&b.into());
                    }
                }
            }
            if n % 30 == 0 {
                let old = s.count();
                for i in 0..SEATS {
                    if s.seats[i].as_ref().is_some_and(|m| m.out.is_none() && m.left.elapsed() > AWAY) {
                        leave(&mut s, i);
                    }
                }
                let over = s.finished();
                if over.is_some() || s.count() != old {
                    s.say(&s.view(&room.code).to_string());
                }
                places = over.map(|p| (s.race.clone(), p));
                if s.count() == 0 {
                    break;
                }
            }
        }
        if let Some((race, p)) = places {
            let _ = hub.db.add_places(&race, &p).await;
        }
    }
    hub.rooms.lock().unwrap().remove(&room.code);
}
