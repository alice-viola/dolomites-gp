//! Everything that is stored, and all SQL. One SQLite file; one writer at a time, readers never wait for it (WAL).
use serde::Serialize;
use sqlx::sqlite::{SqliteConnectOptions, SqliteJournalMode, SqlitePool, SqlitePoolOptions, SqliteSynchronous};
use sqlx::Row;
use std::{collections::HashMap, path::Path, time::Duration};
use tokio::sync::Mutex;

pub type Res<T> = Result<T, sqlx::Error>;
/// The version of the driving, the same number as PHYSICS in js/game/drive.js. When it goes up, the rankings start again.
pub const PHYSICS: i64 = 2;
const ALL: i64 = 0; // the ranking of all time is stored as week 0

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS player(id INTEGER PRIMARY KEY, name TEXT NOT NULL, low TEXT NOT NULL UNIQUE, key BLOB NOT NULL UNIQUE, made INTEGER NOT NULL, seen INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS friend(player INTEGER NOT NULL, friend INTEGER NOT NULL, PRIMARY KEY(player, friend)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS run(id INTEGER PRIMARY KEY, player INTEGER NOT NULL, tag TEXT NOT NULL, race TEXT NOT NULL, kind TEXT NOT NULL, vehicle TEXT NOT NULL, mode TEXT NOT NULL, at INTEGER NOT NULL, seconds REAL NOT NULL, metres INTEGER NOT NULL, top INTEGER NOT NULL, UNIQUE(player, tag));
CREATE INDEX IF NOT EXISTS run_at ON run(player, at);
CREATE TABLE IF NOT EXISTS time(run INTEGER NOT NULL, board TEXT NOT NULL, us INTEGER NOT NULL, PRIMARY KEY(run, board)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS best(board TEXT NOT NULL, kind TEXT NOT NULL, week INTEGER NOT NULL, player INTEGER NOT NULL, us INTEGER NOT NULL, run INTEGER NOT NULL, vehicle TEXT NOT NULL, at INTEGER NOT NULL, ghost TEXT NOT NULL, PRIMARY KEY(board, kind, week, player)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS best_us ON best(board, kind, week, us);
CREATE INDEX IF NOT EXISTS best_ghost ON best(ghost);
CREATE TABLE IF NOT EXISTS place(player INTEGER NOT NULL, at INTEGER NOT NULL, race TEXT NOT NULL, kind TEXT NOT NULL, place INTEGER NOT NULL, cars INTEGER NOT NULL, us INTEGER);
CREATE INDEX IF NOT EXISTS place_at ON place(player, at);
";

pub struct Db {
    pool: SqlitePool,
    pen: Mutex<()>,
}

#[derive(Clone, Debug)]
pub struct Player {
    pub id: i64,
    pub name: String,
}
#[derive(Serialize)]
pub struct Entry {
    pub place: i64,
    pub name: String,
    pub vehicle: String,
    pub us: i64,
    pub at: i64,
    pub ghost: String,
    pub you: bool,
}
#[derive(Serialize)]
pub struct Drive {
    pub at: i64,
    pub race: String,
    pub kind: String,
    pub vehicle: String,
    pub mode: String,
    pub seconds: f64,
    pub metres: i64,
    pub top: i64,
    pub times: Vec<(String, i64)>,
}
/// What the check of a drive found.
pub struct Checked<'a> {
    pub tag: &'a str,
    pub race: &'a str,
    pub kind: &'a str,
    pub vehicle: &'a str,
    pub mode: &'a str,
    pub seconds: f64,
    pub metres: i64,
    pub top: i64,
    pub times: Vec<(String, i64, String)>, // ranking, microseconds, ghost file
}
#[derive(Serialize)]
pub struct Placed {
    pub board: String,
    pub us: i64,
    pub place: i64,
    pub of: i64,
    pub week: i64,
    pub was: Option<i64>, // the player's best time before this drive
    pub best: bool,
}

pub fn now() -> i64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0)
}
/// Weeks since 1970, from Monday to Sunday, midnight in Italy in winter.
pub fn week(t: i64) -> i64 {
    ((t + 3600) / 86400 + 3) / 7
}

impl Db {
    pub async fn open(file: &Path) -> Res<Self> {
        let o = SqliteConnectOptions::new().filename(file).create_if_missing(true).journal_mode(SqliteJournalMode::Wal).synchronous(SqliteSynchronous::Normal).busy_timeout(Duration::from_secs(5));
        let pool = SqlitePoolOptions::new().max_connections(6).connect_with(o).await?;
        // times of an earlier driving stay in the file as best_1, best_2 …, with their ghosts, but in no ranking
        let was: i64 = sqlx::query("PRAGMA user_version").fetch_one(&pool).await?.get(0);
        let mut tx = pool.begin().await?;
        if was < PHYSICS && sqlx::query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'best'").fetch_optional(&mut *tx).await?.is_some() {
            for q in [format!("ALTER TABLE best RENAME TO best_{}", was.max(1)), "DROP INDEX IF EXISTS best_us".into(), "DROP INDEX IF EXISTS best_ghost".into()] {
                sqlx::query(&q).execute(&mut *tx).await?;
            }
        }
        for q in SCHEMA.split(';').map(str::trim).filter(|q| !q.is_empty()) {
            sqlx::query(q).execute(&mut *tx).await?;
        }
        if was < PHYSICS {
            sqlx::query(&format!("PRAGMA user_version = {PHYSICS}")).execute(&mut *tx).await?;
        }
        tx.commit().await?;
        Ok(Db { pool, pen: Mutex::new(()) })
    }

    // ---- players
    pub async fn player(&self, key: &[u8]) -> Res<Option<Player>> {
        Ok(sqlx::query("SELECT id, name FROM player WHERE key = ?").bind(key).fetch_optional(&self.pool).await?.map(|r| Player { id: r.get(0), name: r.get(1) }))
    }
    /// None: another player has this name.
    pub async fn add_player(&self, name: &str, key: &[u8]) -> Res<Option<i64>> {
        let _pen = self.pen.lock().await;
        let r = sqlx::query("INSERT INTO player(name, low, key, made, seen) VALUES(?, ?, ?, ?, ?) ON CONFLICT(low) DO NOTHING").bind(name).bind(name.to_lowercase()).bind(key).bind(now()).bind(now()).execute(&self.pool).await?;
        Ok((r.rows_affected() == 1).then(|| r.last_insert_rowid()))
    }
    pub async fn rename(&self, id: i64, name: &str) -> Res<bool> {
        let _pen = self.pen.lock().await;
        let low = name.to_lowercase();
        let taken = sqlx::query("SELECT 1 FROM player WHERE low = ? AND id <> ?").bind(&low).bind(id).fetch_optional(&self.pool).await?.is_some();
        if !taken {
            sqlx::query("UPDATE player SET name = ?, low = ? WHERE id = ?").bind(name).bind(&low).bind(id).execute(&self.pool).await?;
        }
        Ok(!taken)
    }
    pub async fn friends(&self, id: i64) -> Res<Vec<String>> {
        Ok(sqlx::query("SELECT p.name FROM friend f JOIN player p ON p.id = f.friend WHERE f.player = ? ORDER BY p.low").bind(id).fetch_all(&self.pool).await?.iter().map(|r| r.get(0)).collect())
    }
    /// None: nobody has this name.
    pub async fn befriend(&self, id: i64, name: &str, on: bool) -> Res<Option<()>> {
        let _pen = self.pen.lock().await;
        let Some(r) = sqlx::query("SELECT id FROM player WHERE low = ? AND id <> ?").bind(name.to_lowercase()).bind(id).fetch_optional(&self.pool).await? else { return Ok(None) };
        let q = if on { "INSERT INTO friend(player, friend) VALUES(?, ?) ON CONFLICT DO NOTHING" } else { "DELETE FROM friend WHERE player = ? AND friend = ?" };
        sqlx::query(q).bind(id).bind(r.get::<i64, _>(0)).execute(&self.pool).await?;
        Ok(Some(()))
    }

    // ---- drives and times
    /// Stores a checked drive. A longer recording of the same drive (same tag) takes the place of the earlier one. Returns the places and the files that nobody needs any more.
    pub async fn add_run(&self, player: i64, c: &Checked<'_>) -> Res<(Vec<Placed>, Vec<String>)> {
        let _pen = self.pen.lock().await;
        let (t, w) = (now(), week(now()));
        let mut tx = self.pool.begin().await?;
        let run: i64 = sqlx::query("INSERT INTO run(player, tag, race, kind, vehicle, mode, at, seconds, metres, top) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(player, tag) DO UPDATE SET at = excluded.at, seconds = excluded.seconds, metres = excluded.metres, top = excluded.top RETURNING id")
            .bind(player).bind(c.tag).bind(c.race).bind(c.kind).bind(c.vehicle).bind(c.mode).bind(t).bind(c.seconds).bind(c.metres).bind(c.top).fetch_one(&mut *tx).await?.get(0);
        sqlx::query("UPDATE player SET seen = ? WHERE id = ?").bind(t).bind(player).execute(&mut *tx).await?;
        let (mut out, mut free) = (vec![], vec![]);
        for (board, us, ghost) in &c.times {
            sqlx::query("INSERT INTO time(run, board, us) VALUES(?, ?, ?) ON CONFLICT(run, board) DO UPDATE SET us = min(us, excluded.us)").bind(run).bind(board).bind(us).execute(&mut *tx).await?;
            let (mut best, mut was, mut used) = (false, None, false);
            for k in [ALL, w] {
                let old = sqlx::query("SELECT us, ghost FROM best WHERE board = ? AND kind = ? AND week = ? AND player = ?").bind(board).bind(c.kind).bind(k).bind(player).fetch_optional(&mut *tx).await?;
                let o: Option<i64> = old.as_ref().map(|r| r.get(0));
                if k == ALL {
                    was = o;
                }
                if o.is_none_or(|o| *us < o) {
                    sqlx::query("INSERT INTO best(board, kind, week, player, us, run, vehicle, at, ghost) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(board, kind, week, player) DO UPDATE SET us = excluded.us, run = excluded.run, vehicle = excluded.vehicle, at = excluded.at, ghost = excluded.ghost")
                        .bind(board).bind(c.kind).bind(k).bind(player).bind(us).bind(run).bind(c.vehicle).bind(t).bind(ghost).execute(&mut *tx).await?;
                    used = true;
                    best |= k == ALL;
                    if let Some(r) = old {
                        free.push(r.get::<String, _>(1));
                    }
                }
            }
            if !used {
                free.push(ghost.clone());
            }
            let (mut of, mut place) = ([0i64; 2], [1i64; 2]);
            for (i, k) in [ALL, w].into_iter().enumerate() {
                let mine: i64 = sqlx::query("SELECT us FROM best WHERE board = ? AND kind = ? AND week = ? AND player = ?").bind(board).bind(c.kind).bind(k).bind(player).fetch_one(&mut *tx).await?.get(0);
                let r = sqlx::query("SELECT count(*), sum(us < ?) FROM best WHERE board = ? AND kind = ? AND week = ?").bind(mine).bind(board).bind(c.kind).bind(k).fetch_one(&mut *tx).await?;
                (of[i], place[i]) = (r.get(0), r.get::<i64, _>(1) + 1);
            }
            out.push(Placed { board: board.clone(), us: *us, place: place[0], of: of[0], week: place[1], was, best });
        }
        let mut gone = vec![];
        for g in free {
            if sqlx::query("SELECT 1 FROM best WHERE ghost = ? LIMIT 1").bind(&g).fetch_optional(&mut *tx).await?.is_none() {
                gone.push(g);
            }
        }
        tx.commit().await?;
        Ok((out, gone))
    }
    pub async fn add_places(&self, race: &str, l: &[(i64, String, i64, Option<i64>)]) -> Res<()> {
        let _pen = self.pen.lock().await;
        for (player, kind, place, us) in l {
            sqlx::query("INSERT INTO place(player, at, race, kind, place, cars, us) VALUES(?, ?, ?, ?, ?, ?, ?)").bind(player).bind(now()).bind(race).bind(kind).bind(place).bind(l.len() as i64).bind(us).execute(&self.pool).await?;
        }
        Ok(())
    }
    /// Weekly times older than last week go; returns the ghost files that go with them.
    pub async fn tidy(&self) -> Res<Vec<String>> {
        let _pen = self.pen.lock().await;
        let w = week(now()) - 1;
        let g: Vec<String> = sqlx::query("SELECT ghost FROM best WHERE week > 0 AND week < ? AND ghost NOT IN (SELECT ghost FROM best WHERE week = 0 OR week >= ?)").bind(w).bind(w).fetch_all(&self.pool).await?.iter().map(|r| r.get(0)).collect();
        sqlx::query("DELETE FROM best WHERE week > 0 AND week < ?").bind(w).execute(&self.pool).await?;
        Ok(g)
    }

    // ---- rankings
    /// span: "week", "all" or "friends". The first hundred, and the player's own line wherever it is.
    pub async fn ranking(&self, board: &str, kind: &str, span: &str, me: i64) -> Res<(Vec<Entry>, i64)> {
        let k = if span == "week" { week(now()) } else { ALL };
        let who = if span == "friends" { "AND (b.player = ?4 OR b.player IN (SELECT friend FROM friend WHERE player = ?4))" } else { "AND ?4 = ?4" };
        let rows = sqlx::query(&format!("SELECT p.name, b.vehicle, b.us, b.at, b.ghost, b.player FROM best b JOIN player p ON p.id = b.player WHERE b.board = ?1 AND b.kind = ?2 AND b.week = ?3 {who} ORDER BY b.us, b.at LIMIT 100")).bind(board).bind(kind).bind(k).bind(me).fetch_all(&self.pool).await?;
        let (mut l, mut place, mut last): (Vec<Entry>, i64, i64) = (vec![], 0, -1);
        for (i, r) in rows.iter().enumerate() {
            let us: i64 = r.get(2);
            if us != last {
                place = i as i64 + 1;
                last = us;
            }
            l.push(Entry { place, name: r.get(0), vehicle: r.get(1), us, at: r.get(3), ghost: r.get(4), you: r.get::<i64, _>(5) == me });
        }
        let of: i64 = sqlx::query(&format!("SELECT count(*) FROM best b WHERE b.board = ?1 AND b.kind = ?2 AND b.week = ?3 {who}")).bind(board).bind(kind).bind(k).bind(me).fetch_one(&self.pool).await?.get(0);
        if me > 0 && of > 100 && !l.iter().any(|e| e.you) {
            if let Some(r) = sqlx::query("SELECT p.name, b.vehicle, b.us, b.at, b.ghost, (SELECT count(*) + 1 FROM best c WHERE c.board = b.board AND c.kind = b.kind AND c.week = b.week AND c.us < b.us) FROM best b JOIN player p ON p.id = b.player WHERE b.board = ? AND b.kind = ? AND b.week = ? AND b.player = ?").bind(board).bind(kind).bind(k).bind(me).fetch_optional(&self.pool).await? {
                l.push(Entry { place: r.get(5), name: r.get(0), vehicle: r.get(1), us: r.get(2), at: r.get(3), ghost: r.get(4), you: true });
            }
        }
        Ok((l, of))
    }
    /// For every ranking of a kind of vehicle: how many, the first, the player and whoever is just ahead of them.
    pub async fn overview(&self, kind: &str, me: i64) -> Res<HashMap<String, serde_json::Value>> {
        let one = |r: &sqlx::sqlite::SqliteRow| serde_json::json!({ "name": r.get::<String, _>("name"), "us": r.get::<i64, _>("us"), "ghost": r.get::<String, _>("ghost") });
        let mut o = HashMap::new();
        for r in sqlx::query("SELECT board, count(*) n, min(us) us FROM best WHERE kind = ? AND week = 0 GROUP BY board").bind(kind).fetch_all(&self.pool).await? {
            let (board, n): (String, i64) = (r.get(0), r.get(1));
            const PICK: &str = "SELECT p.name name, b.us us, b.ghost ghost FROM best b JOIN player p ON p.id = b.player WHERE b.board = ? AND b.kind = ? AND b.week = 0";
            let first = sqlx::query(&format!("{PICK} ORDER BY b.us LIMIT 1")).bind(&board).bind(kind).fetch_one(&self.pool).await?;
            let mut v = serde_json::json!({ "of": n, "first": one(&first) });
            if let Some(m) = sqlx::query(&format!("{PICK} AND b.player = ?")).bind(&board).bind(kind).bind(me).fetch_optional(&self.pool).await? {
                let us: i64 = m.get("us");
                v["mine"] = one(&m);
                v["place"] = sqlx::query("SELECT count(*) + 1 FROM best WHERE board = ? AND kind = ? AND week = 0 AND us < ?").bind(&board).bind(kind).bind(us).fetch_one(&self.pool).await?.get::<i64, _>(0).into();
                if let Some(n) = sqlx::query(&format!("{PICK} AND b.us < ? ORDER BY b.us DESC LIMIT 1")).bind(&board).bind(kind).bind(us).fetch_optional(&self.pool).await? {
                    v["next"] = one(&n);
                }
            }
            o.insert(board, v);
        }
        Ok(o)
    }
    pub async fn drives(&self, me: i64, limit: i64) -> Res<Vec<Drive>> {
        let mut l = vec![];
        for r in sqlx::query("SELECT id, at, race, kind, vehicle, mode, seconds, metres, top FROM run WHERE player = ? ORDER BY at DESC, id DESC LIMIT ?").bind(me).bind(limit).fetch_all(&self.pool).await? {
            let times = sqlx::query("SELECT board, us FROM time WHERE run = ? ORDER BY board").bind(r.get::<i64, _>(0)).fetch_all(&self.pool).await?.iter().map(|t| (t.get(0), t.get(1))).collect();
            l.push(Drive { at: r.get(1), race: r.get(2), kind: r.get(3), vehicle: r.get(4), mode: r.get(5), seconds: r.get(6), metres: r.get(7), top: r.get(8), times });
        }
        Ok(l)
    }
    pub async fn totals(&self, me: i64) -> Res<(i64, f64, f64)> {
        let r = sqlx::query("SELECT count(*), coalesce(sum(seconds), 0.0), coalesce(sum(metres), 0) * 1.0 FROM run WHERE player = ?").bind(me).fetch_one(&self.pool).await?;
        Ok((r.get(0), r.get(1), r.get(2)))
    }
}
