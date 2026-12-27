//! The check of a drive by the game's own physics (server/judge.mjs, run by Node). One process, one drive after the other.
use serde::Deserialize;
use std::{path::PathBuf, process::Stdio, time::Duration};
use tokio::{io::{AsyncBufReadExt, AsyncWriteExt, BufReader, Lines}, process::{Child, ChildStdin, ChildStdout, Command}, sync::Mutex, time::timeout};

#[derive(Deserialize, Debug)]
pub struct Found {
    pub board: String,
    pub us: i64,
    pub ghost: String,
}
#[derive(Deserialize, Debug)]
pub struct Verdict {
    pub id: String,
    pub ok: bool,
    #[serde(default)]
    pub error: String,
    #[serde(default)]
    pub race: String,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub vehicle: String,
    #[serde(default)]
    pub mode: String,
    #[serde(default)]
    pub seconds: f64,
    #[serde(default)]
    pub metres: i64,
    #[serde(default)]
    pub top: i64,
    #[serde(default)]
    pub results: Vec<Found>,
}
struct Helper {
    _child: Child,
    to: ChildStdin,
    from: Lines<BufReader<ChildStdout>>,
}
pub struct Judge {
    script: PathBuf,
    ghosts: PathBuf,
    helper: Mutex<Option<Helper>>,
}

impl Judge {
    pub fn new(script: PathBuf, ghosts: PathBuf) -> Self {
        Judge { script, ghosts, helper: Mutex::new(None) }
    }
    async fn start(&self) -> Result<Helper, String> {
        let mut child = Command::new("node").arg("--max-old-space-size=400").arg(&self.script).stdin(Stdio::piped()).stdout(Stdio::piped()).kill_on_drop(true).spawn().map_err(|e| format!("Node does not start: {e}"))?;
        let (to, out) = (child.stdin.take().unwrap(), child.stdout.take().unwrap());
        let mut from = BufReader::new(out).lines();
        timeout(Duration::from_secs(10), from.next_line()).await.map_err(|_| "Node does not answer")?.map_err(|e| e.to_string())?.ok_or("Node stopped at once")?;
        Ok(Helper { _child: child, to, from })
    }
    /// The drives wait here for each other.
    pub async fn check(&self, id: &str, file: &std::path::Path) -> Result<Verdict, String> {
        let mut h = self.helper.lock().await;
        let mut x = match h.take() {
            Some(x) => x,
            None => self.start().await?,
        };
        let job = serde_json::json!({ "id": id, "file": file, "out": self.ghosts }).to_string() + "\n";
        let answer = async {
            x.to.write_all(job.as_bytes()).await.map_err(|e| e.to_string())?;
            x.from.next_line().await.map_err(|e| e.to_string())?.ok_or("Node stopped".to_string())
        };
        let line = timeout(Duration::from_secs(60), answer).await.map_err(|_| "the check took too long".to_string())??; // on an error x is dropped: the process ends, the next drive starts a new one
        let v: Verdict = serde_json::from_str(&line).map_err(|e| e.to_string())?;
        if v.id != id {
            return Err("the answer belongs to another drive".into());
        }
        *h = Some(x);
        Ok(v)
    }
}
