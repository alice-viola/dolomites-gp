//! The server of DolomitesGP: names, rankings, ghosts, live groups, and for a test at home also the game itself.
//! cargo run --release -- --game <folder of the game> --data <folder for what it stores>
//! http on --http (8810), https and WebTransport (UDP) on --https (8811). Without --cert and --key it makes its own certificate, valid for 13 days.
mod db;
mod h3;
mod judge;
mod live;

use axum::{body::{Body, Bytes}, extract::{connect_info::Connected, ConnectInfo, DefaultBodyLimit, Path as Part, Query, Request, State as St, WebSocketUpgrade}, http::{header, HeaderMap, HeaderValue, Method, StatusCode, Uri}, middleware::{self, Next}, response::{IntoResponse, Response}, routing::{get, post}, serve::IncomingStream, Json, Router};
use db::{Checked, Db, Player};
use serde_json::{json, Value};
use std::{collections::HashMap, net::{IpAddr, SocketAddr}, path::{Path, PathBuf}, sync::{atomic::{AtomicU64, Ordering::Relaxed}, Arc, Mutex}, time::{Duration, Instant}};
use tokio::{net::{TcpListener, TcpStream}, sync::{mpsc, watch}, io::AsyncReadExt};

pub struct App {
    db: Arc<Db>,
    hub: Arc<live::Hub>,
    judge: judge::Judge,
    game: Option<PathBuf>,
    data: PathBuf,
    http: u16,
    https: u16,
    pin: Option<String>, // fingerprint of a certificate of our own, for WebTransport
    jobs: AtomicU64,
    calm: Mutex<HashMap<(IpAddr, &'static str), (f64, Instant)>>,
}
type S = St<Arc<App>>;
type Answer = Result<Response, Bad>;

/// What the player reads when something does not work.
struct Bad(StatusCode, String);
impl IntoResponse for Bad {
    fn into_response(self) -> Response {
        (self.0, Json(json!({ "error": self.1 }))).into_response()
    }
}
impl From<sqlx::Error> for Bad {
    fn from(e: sqlx::Error) -> Self {
        eprintln!("database: {e}");
        Bad(StatusCode::INTERNAL_SERVER_ERROR, "The server has a problem with its data.".into())
    }
}
fn bad<T>(c: u16, t: &str) -> Result<T, Bad> {
    Err(Bad(StatusCode::from_u16(c).unwrap(), t.into()))
}

/// Players' keys are long random numbers, so a plain hash is enough; the key itself is never stored.
pub fn hash(key: &str) -> Vec<u8> {
    let k: String = key.chars().filter(|c| c.is_ascii_alphanumeric()).map(|c| c.to_ascii_uppercase()).collect();
    ring::digest::digest(&ring::digest::SHA256, k.as_bytes()).as_ref().to_vec()
}
fn new_key() -> String {
    const A: &[u8; 32] = b"0123456789ABCDEFGHJKMNPQRSTVWXYZ"; // no I, L, O, U
    let mut b = [0u8; 16];
    ring::rand::SecureRandom::fill(&ring::rand::SystemRandom::new(), &mut b).expect("random numbers");
    b.chunks(4).map(|c| c.iter().map(|x| A[(x & 31) as usize] as char).collect::<String>()).collect::<Vec<_>>().join("-")
}
fn clean_name(s: &str) -> Option<String> {
    let n = s.split_whitespace().collect::<Vec<_>>().join(" ");
    let len = n.chars().count();
    ((2..=16).contains(&len) && n.chars().any(char::is_alphabetic) && n.chars().all(|c| c.is_alphanumeric() || " -_.'".contains(c))).then_some(n)
}

#[derive(Clone, Copy)]
struct Peer(IpAddr);
impl Connected<IncomingStream<'_, TcpListener>> for Peer {
    fn connect_info(s: IncomingStream<'_, TcpListener>) -> Self {
        Peer(s.remote_addr().ip())
    }
}
impl Connected<IncomingStream<'_, Tls>> for Peer {
    fn connect_info(s: IncomingStream<'_, Tls>) -> Self {
        Peer(s.remote_addr().ip())
    }
}
impl App {
    /// At most `most` at once, then `per_minute`.
    fn calm(&self, ip: IpAddr, what: &'static str, most: f64, per_minute: f64) -> Result<(), Bad> {
        let mut m = self.calm.lock().unwrap();
        if m.len() > 20_000 {
            m.retain(|_, v| v.1.elapsed() < Duration::from_secs(600));
        }
        let e = m.entry((ip, what)).or_insert((most, Instant::now()));
        e.0 = (e.0 + e.1.elapsed().as_secs_f64() * per_minute / 60.).min(most);
        e.1 = Instant::now();
        if e.0 < 1. {
            return bad(429, "Too fast. Please wait a minute.");
        }
        e.0 -= 1.;
        Ok(())
    }
    async fn who(&self, h: &HeaderMap) -> Result<Option<Player>, Bad> {
        match h.get("x-key").and_then(|v| v.to_str().ok()) {
            Some(k) => Ok(self.db.player(&hash(k)).await?),
            None => Ok(None),
        }
    }
    async fn me(&self, h: &HeaderMap) -> Result<Player, Bad> {
        match self.who(h).await? {
            Some(p) => Ok(p),
            None => bad(401, "Please choose a name first."),
        }
    }
    async fn drop_ghosts(&self, l: Vec<String>) {
        for g in l {
            let _ = tokio::fs::remove_file(self.data.join("ghosts").join(g + ".gz")).await;
        }
    }
}

async fn hello(St(a): S, ConnectInfo(Peer(ip)): ConnectInfo<Peer>) -> Json<Value> {
    // a link with "localhost" is of no use to others: the game on this computer learns its address in the network
    let lan = if ip.to_canonical().is_loopback() && a.pin.is_some() { addresses().first().map(|i| format!("http://{i}:{}", a.http)) } else { None };
    Json(json!({ "lan": lan, "game": "DolomitesGP", "physics": db::PHYSICS, "https": a.https, "pin": a.pin, "groups": a.hub.open().len(), "busy": a.hub.busy() }))
}
async fn sign_up(St(a): S, ConnectInfo(Peer(ip)): ConnectInfo<Peer>, Json(v): Json<Value>) -> Answer {
    a.calm(ip, "name", 12., 1.)?;
    let Some(name) = clean_name(v["name"].as_str().unwrap_or("")) else { return bad(400, "A name has 2 to 16 letters or numbers.") };
    let key = new_key();
    match a.db.add_player(&name, &hash(&key)).await? {
        Some(_) => Ok(Json(json!({ "name": name, "key": key })).into_response()),
        None => bad(409, "This name is taken."),
    }
}
async fn my_page(St(a): S, h: HeaderMap) -> Answer {
    let p = a.me(&h).await?;
    let (n, seconds, metres) = a.db.totals(p.id).await?;
    Ok(Json(json!({ "name": p.name, "friends": a.db.friends(p.id).await?, "drives": a.db.drives(p.id, 60).await?, "total": { "drives": n, "seconds": seconds, "metres": metres } })).into_response())
}
async fn rename(St(a): S, h: HeaderMap, Json(v): Json<Value>) -> Answer {
    let p = a.me(&h).await?;
    let Some(name) = clean_name(v["name"].as_str().unwrap_or("")) else { return bad(400, "A name has 2 to 16 letters or numbers.") };
    if a.db.rename(p.id, &name).await? {
        Ok(Json(json!({ "name": name })).into_response())
    } else {
        bad(409, "This name is taken.")
    }
}
async fn friend(St(a): S, ConnectInfo(Peer(ip)): ConnectInfo<Peer>, h: HeaderMap, Json(v): Json<Value>) -> Answer {
    a.calm(ip, "friend", 30., 20.)?;
    let p = a.me(&h).await?;
    match a.db.befriend(p.id, v["name"].as_str().unwrap_or("").trim(), v["on"].as_bool().unwrap_or(true)).await? {
        Some(()) => Ok(Json(json!({ "friends": a.db.friends(p.id).await? })).into_response()),
        None => bad(404, "Nobody has this name."),
    }
}
/// A recorded drive. It is driven again here, and only what the check finds counts.
async fn add_run(St(a): S, ConnectInfo(Peer(ip)): ConnectInfo<Peer>, h: HeaderMap, body: Bytes) -> Answer {
    a.calm(ip, "run", 20., 12.)?;
    let p = a.me(&h).await?;
    let tag = h.get("x-tag").and_then(|v| v.to_str().ok()).filter(|t| (8..=40).contains(&t.len()) && t.chars().all(|c| c.is_ascii_alphanumeric())).ok_or(Bad(StatusCode::BAD_REQUEST, "This drive has no number.".into()))?;
    let job = format!("{:x}-{:x}", db::now(), a.jobs.fetch_add(1, Relaxed));
    let file = a.data.join("jobs").join(&job);
    let io = |e: std::io::Error| {
        eprintln!("file: {e}");
        Bad(StatusCode::INTERNAL_SERVER_ERROR, "The server cannot store the drive.".into())
    };
    tokio::fs::write(&file, &body).await.map_err(io)?;
    let v = a.judge.check(&job, &file).await;
    let _ = tokio::fs::remove_file(&file).await;
    let v = match v {
        Ok(v) if v.ok => v,
        Ok(v) => return bad(422, &format!("The drive could not be checked: {}.", v.error)),
        Err(e) => {
            eprintln!("check: {e}");
            return bad(503, "The server could not check the drive.");
        }
    };
    let c = Checked { tag, race: &v.race, kind: &v.kind, vehicle: &v.vehicle, mode: &v.mode, seconds: v.seconds, metres: v.metres, top: v.top, times: v.results.iter().map(|r| (r.board.clone(), r.us, r.ghost.clone())).collect() };
    let (places, gone) = a.db.add_run(p.id, &c).await?;
    a.drop_ghosts(gone).await;
    Ok(Json(json!({ "metres": v.metres, "top": v.top, "places": places })).into_response())
}
async fn overview(St(a): S, h: HeaderMap, Query(q): Query<HashMap<String, String>>) -> Answer {
    let me = a.who(&h).await?.map_or(-1, |p| p.id);
    Ok(Json(a.db.overview(q.get("kind").map_or("car", |s| s), me).await?).into_response())
}
async fn ranking(St(a): S, h: HeaderMap, Query(q): Query<HashMap<String, String>>) -> Answer {
    let me = a.who(&h).await?.map_or(-1, |p| p.id);
    let g = |k: &str, d: &'static str| q.get(k).cloned().unwrap_or(d.into());
    let (rows, of) = a.db.ranking(&g("board", "lap"), &g("kind", "car"), &g("span", "all"), me).await?;
    Ok(Json(json!({ "rows": rows, "of": of })).into_response())
}
async fn ghost(St(a): S, Part(n): Part<String>) -> Answer {
    if n.len() > 40 || !n.chars().all(|c| c.is_ascii_alphanumeric() || c == '-') {
        return bad(404, "There is no such ghost.");
    }
    match tokio::fs::read(a.data.join("ghosts").join(n + ".gz")).await {
        Ok(b) => Ok(([(header::CONTENT_TYPE, "application/octet-stream"), (header::CACHE_CONTROL, "public, max-age=31536000, immutable")], b).into_response()),
        Err(_) => bad(404, "There is no such ghost."),
    }
}
async fn groups(St(a): S) -> Json<Value> {
    Json(json!({ "groups": a.hub.open() }))
}
async fn socket(St(a): S, w: WebSocketUpgrade) -> Response {
    w.max_message_size(16384).on_upgrade(move |s| a.hub.clone().socket(s))
}

// ---- the game's files, for a test at home; on the internet they come from somewhere else
async fn files(St(a): S, uri: Uri, h: HeaderMap) -> Response {
    let Some(root) = &a.game else { return StatusCode::NOT_FOUND.into_response() };
    let p = uri.path().trim_start_matches('/');
    let p = if p.is_empty() { "index.html" } else { p };
    let open = p == "index.html" || ["js/", "css/", "assets/", "vendor/"].iter().any(|d| p.starts_with(d));
    if !open || p.split('/').any(|x| x.is_empty() || x.starts_with('.')) || p.contains(['\\', '%']) {
        return StatusCode::NOT_FOUND.into_response();
    }
    let f = root.join(p);
    let Ok(m) = tokio::fs::metadata(&f).await else { return StatusCode::NOT_FOUND.into_response() };
    let tag = format!("\"{:x}-{:x}\"", m.len(), m.modified().ok().and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok()).map_or(0, |d| d.as_millis()));
    let head = [(header::ETAG, tag.clone()), (header::CACHE_CONTROL, "no-cache".to_string())];
    if h.get(header::IF_NONE_MATCH).is_some_and(|v| v.as_bytes() == tag.as_bytes()) {
        return (StatusCode::NOT_MODIFIED, head).into_response();
    }
    let kind = match f.extension().and_then(|e| e.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "js" | "mjs" => "text/javascript; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "json" => "application/json",
        "svg" => "image/svg+xml",
        "jpg" => "image/jpeg",
        "png" => "image/png",
        "webp" => "image/webp",
        "woff2" => "font/woff2",
        _ => "application/octet-stream",
    };
    let Ok(file) = tokio::fs::File::open(&f).await else { return StatusCode::NOT_FOUND.into_response() };
    // in pieces: many players on slow lines must not hold whole files of 30 MB in the memory
    let pieces = futures_util::stream::unfold(Some(file), |file| async move {
        let (mut file, mut b) = (file?, Vec::with_capacity(128 * 1024));
        match file.read_buf(&mut b).await {
            Ok(0) => None,
            Ok(_) => Some((Ok::<_, std::io::Error>(Bytes::from(b)), Some(file))),
            Err(e) => Some((Err(e), None)),
        }
    });
    (head, [(header::CONTENT_TYPE, kind.to_string()), (header::CONTENT_LENGTH, m.len().to_string())], Body::from_stream(pieces)).into_response()
}
/// The authority that gives out certificates asks here whether the name is ours; certbot puts the answers into the folder "acme" of the data.
async fn acme(St(a): S, Part(n): Part<String>) -> Response {
    if n.is_empty() || !n.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_') {
        return StatusCode::NOT_FOUND.into_response();
    }
    match tokio::fs::read(a.data.join("acme/.well-known/acme-challenge").join(n)).await {
        Ok(b) => ([(header::CONTENT_TYPE, "text/plain")], b).into_response(),
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}
/// The page may come from another address than the server; the player's key travels in a header, never by itself like a cookie.
async fn cors(r: Request, next: Next) -> Response {
    let mut a = if r.method() == Method::OPTIONS { StatusCode::NO_CONTENT.into_response() } else { next.run(r).await };
    for (k, v) in [("access-control-allow-origin", "*"), ("access-control-allow-headers", "content-type, x-key, x-tag"), ("access-control-allow-methods", "GET, POST"), ("access-control-max-age", "86400")] {
        a.headers_mut().insert(k, HeaderValue::from_static(v));
    }
    a
}
/// Plain http is only for this computer: sound and UDP need a safe address, so everybody else goes on to https.
async fn safe(St(a): S, r: Request, next: Next) -> Response {
    let host = r.headers().get(header::HOST).and_then(|h| h.to_str().ok()).unwrap_or("");
    let name = if host.starts_with('[') { host.split_inclusive(']').next().unwrap_or("") } else { host.split(':').next().unwrap_or("") };
    if ["localhost", "127.0.0.1", "[::1]", ""].contains(&name) || r.uri().path().starts_with("/.well-known/acme-challenge/") {
        return next.run(r).await;
    }
    let port = if a.https == 443 { String::new() } else { format!(":{}", a.https) };
    let to = format!("https://{}{port}{}", name.strip_prefix("www.").unwrap_or(name), r.uri().path_and_query().map_or("/", |p| p.as_str()));
    match HeaderValue::from_str(&to) {
        Ok(v) => (StatusCode::TEMPORARY_REDIRECT, [(header::LOCATION, v)], Body::empty()).into_response(),
        Err(_) => StatusCode::BAD_REQUEST.into_response(),
    }
}

/// One address for everybody: names and times are kept per address in the browser, so www.… goes to the name without it.
async fn one_name(St(a): S, r: Request, next: Next) -> Response {
    let host = r.headers().get(header::HOST).and_then(|h| h.to_str().ok()).unwrap_or("");
    match host.strip_prefix("www.") {
        Some(name) if a.pin.is_none() => match HeaderValue::from_str(&format!("https://{name}{}", r.uri().path_and_query().map_or("/", |p| p.as_str()))) {
            Ok(v) => (StatusCode::PERMANENT_REDIRECT, [(header::LOCATION, v)], Body::empty()).into_response(),
            Err(_) => StatusCode::BAD_REQUEST.into_response(),
        },
        _ => next.run(r).await,
    }
}

/// https for axum: the greeting of each connection runs beside the others.
struct Tls {
    rx: mpsc::Receiver<(tokio_rustls::server::TlsStream<TcpStream>, SocketAddr)>,
    at: SocketAddr,
}
impl Tls {
    fn new(l: TcpListener, c: watch::Receiver<Arc<rustls::ServerConfig>>) -> Self {
        let (tx, rx) = mpsc::channel(64);
        let at = l.local_addr().unwrap();
        tokio::spawn(async move {
            loop {
                let Ok((s, from)) = l.accept().await else { tokio::time::sleep(Duration::from_millis(50)).await; continue };
                let _ = s.set_nodelay(true);
                let (tx, acceptor) = (tx.clone(), tokio_rustls::TlsAcceptor::from(c.borrow().clone()));
                tokio::spawn(async move {
                    if let Ok(Ok(s)) = tokio::time::timeout(Duration::from_secs(10), acceptor.accept(s)).await {
                        let _ = tx.send((s, from)).await;
                    }
                });
            }
        });
        Tls { rx, at }
    }
}
impl axum::serve::Listener for Tls {
    type Io = tokio_rustls::server::TlsStream<TcpStream>;
    type Addr = SocketAddr;
    async fn accept(&mut self) -> (Self::Io, Self::Addr) {
        match self.rx.recv().await {
            Some(x) => x,
            None => std::future::pending().await,
        }
    }
    fn local_addr(&self) -> std::io::Result<SocketAddr> {
        Ok(self.at)
    }
}

type Chain = (Vec<rustls::pki_types::CertificateDer<'static>>, rustls::pki_types::PrivateKeyDer<'static>);
/// Our own certificate. Browsers accept its fingerprint for WebTransport only when it is valid for at most 14 days, so a new one is made after ten.
fn own_certificate(dir: &Path) -> Result<Chain, String> {
    let (c, k) = (dir.join("own.crt.der"), dir.join("own.key.der"));
    let fresh = std::fs::metadata(&c).and_then(|m| m.modified()).ok().and_then(|t| t.elapsed().ok()).is_some_and(|a| a < Duration::from_secs(10 * 86400));
    if !fresh || !k.exists() {
        let mut names = vec!["localhost".to_string()];
        if let Ok(o) = std::process::Command::new("hostname").output() {
            names.extend(String::from_utf8(o.stdout).ok().map(|s| s.trim().to_string()).filter(|s| !s.is_empty() && s.is_ascii()));
        }
        let mut p = rcgen::CertificateParams::new(names).map_err(|e| e.to_string())?;
        let t = std::time::SystemTime::now();
        (p.not_before, p.not_after) = ((t - Duration::from_secs(3600)).into(), (t + Duration::from_secs(13 * 86400)).into());
        p.distinguished_name.push(rcgen::DnType::CommonName, "DolomitesGP at home");
        let key = rcgen::KeyPair::generate().map_err(|e| e.to_string())?; // ECDSA P-256
        let cert = p.self_signed(&key).map_err(|e| e.to_string())?;
        std::fs::write(&c, cert.der()).map_err(|e| e.to_string())?;
        std::fs::write(&k, key.serialize_der()).map_err(|e| e.to_string())?;
        #[cfg(unix)]
        let _ = std::fs::set_permissions(&k, std::os::unix::fs::PermissionsExt::from_mode(0o600));
    }
    let read = |p: &Path| std::fs::read(p).map_err(|e| e.to_string());
    Ok((vec![read(&c)?.into()], rustls::pki_types::PrivateKeyDer::Pkcs8(read(&k)?.into())))
}
fn pem(cert: &Path, key: &Path) -> Result<Chain, String> {
    use rustls::pki_types::pem::PemObject;
    let c = rustls::pki_types::CertificateDer::pem_file_iter(cert).map_err(|e| e.to_string())?.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())?;
    Ok((c, rustls::pki_types::PrivateKeyDer::from_pem_file(key).map_err(|e| e.to_string())?))
}

/// Addresses of this computer that others on the same network can reach, the one of its main connection first.
fn addresses() -> Vec<IpAddr> {
    // connecting a UDP socket sends nothing, it only asks which way a packet would go
    let main = std::net::UdpSocket::bind("0.0.0.0:0").and_then(|s| s.connect("9.9.9.9:9").and_then(|_| s.local_addr())).ok().map(|a| a.ip()).filter(|a| matches!(a, IpAddr::V4(v) if v.is_private()));
    let mut l: Vec<IpAddr> = main.into_iter().collect();
    unsafe {
        let mut p: *mut libc::ifaddrs = std::ptr::null_mut();
        if libc::getifaddrs(&mut p) == 0 {
            let mut q = p;
            while let Some(i) = q.as_ref() {
                if !i.ifa_addr.is_null() && (*i.ifa_addr).sa_family as i32 == libc::AF_INET && i.ifa_flags & libc::IFF_UP as u32 != 0 {
                    let a = std::net::Ipv4Addr::from(u32::from_be((*(i.ifa_addr as *const libc::sockaddr_in)).sin_addr.s_addr));
                    if a.is_private() && i.ifa_flags & libc::IFF_POINTOPOINT as u32 == 0 && !l.contains(&IpAddr::V4(a)) {
                        l.push(IpAddr::V4(a));
                    }
                }
                q = i.ifa_next;
            }
            libc::freeifaddrs(p);
        }
    }
    l
}

#[tokio::main]
async fn main() {
    if let Err(e) = start().await {
        eprintln!("The server stops: {e}");
        std::process::exit(1);
    }
}
#[allow(deprecated)] // ring is enough here, the other library needs minutes to build
async fn start() -> Result<(), String> {
    let mut o: HashMap<String, String> = HashMap::new();
    let mut it = std::env::args().skip(1);
    while let Some(k) = it.next() {
        let k = k.strip_prefix("--").ok_or(format!("unknown word: {k}"))?.to_string();
        if !["game", "data", "http", "https", "cert", "key", "judge"].contains(&k.as_str()) {
            return Err(format!("unknown option: --{k}"));
        }
        let v = it.next().ok_or(format!("--{k} needs a value"))?;
        o.insert(k, v);
    }
    let port = |k: &str, d: u16| o.get(k).map_or(Ok(d), |v| v.parse::<u16>().map_err(|_| format!("--{k} is not a number")));
    let (http, https) = (port("http", 8810)?, port("https", 8811)?);
    let data = PathBuf::from(o.get("data").cloned().unwrap_or("data".into()));
    for d in ["ghosts", "jobs", "tls", "acme/.well-known/acme-challenge"] {
        std::fs::create_dir_all(data.join(d)).map_err(|e| format!("{}: {e}", data.display()))?;
    }
    let data = data.canonicalize().map_err(|e| e.to_string())?;
    let game = o.get("game").map(|g| PathBuf::from(g).canonicalize().map_err(|e| format!("{g}: {e}"))).transpose()?;
    let script = o.get("judge").map(PathBuf::from).or(game.as_ref().map(|g| g.join("server/judge.mjs"))).ok_or("--game or --judge is needed for the check of the drives")?;

    let _ = rustls::crypto::ring::default_provider().install_default();
    let (chain, pin) = match (o.get("cert"), o.get("key")) {
        (Some(c), Some(k)) => (pem(Path::new(c), Path::new(k))?, None),
        _ => {
            let c = own_certificate(&data.join("tls"))?;
            let pin = ring::digest::digest(&ring::digest::SHA256, &c.0[0]).as_ref().iter().map(|b| format!("{b:02x}")).collect();
            (c, Some(pin))
        }
    };
    let config = |chain: &Chain, alpn: &[u8]| -> Result<rustls::ServerConfig, String> {
        let mut c = rustls::ServerConfig::builder().with_no_client_auth().with_single_cert(chain.0.clone(), chain.1.clone_key()).map_err(|e| e.to_string())?;
        c.alpn_protocols = vec![alpn.to_vec()];
        Ok(c)
    };

    let db = Arc::new(Db::open(&data.join("trentinogp.db")).await.map_err(|e| format!("database: {e}"))?);
    let hub = live::Hub::new(db.clone());
    let app = Arc::new(App { db, hub: hub.clone(), judge: judge::Judge::new(script, data.join("ghosts")), game, data, http, https, pin, jobs: AtomicU64::new(0), calm: Default::default() });
    let api = Router::new().route("/hello", get(hello)).route("/players", post(sign_up)).route("/me", get(my_page).post(rename)).route("/friends", post(friend)).route("/runs", post(add_run).layer(DefaultBodyLimit::max(1_000_000))).route("/overview", get(overview)).route("/ranking", get(ranking)).route("/ghosts/{name}", get(ghost)).route("/groups", get(groups)).layer(middleware::from_fn(cors));
    let all = Router::new().nest("/api", api).route("/live", get(socket)).route("/.well-known/acme-challenge/{name}", get(acme)).fallback(files).with_state(app.clone()).layer(middleware::from_fn_with_state(app.clone(), one_name));
    let plain = all.clone().layer(middleware::from_fn_with_state(app.clone(), safe));

    // UDP: WebTransport
    let quic = move |chain: &Chain| -> Result<quinn::ServerConfig, String> {
        let mut q = quinn::ServerConfig::with_crypto(Arc::new(quinn::crypto::rustls::QuicServerConfig::try_from(config(chain, b"h3")?).map_err(|e| e.to_string())?));
        let mut t = quinn::TransportConfig::default();
        t.max_idle_timeout(Some(Duration::from_secs(12).try_into().unwrap())).keep_alive_interval(Some(Duration::from_secs(4))).datagram_receive_buffer_size(Some(64 * 1024)).datagram_send_buffer_size(16 * 1024).max_concurrent_bidi_streams(4u8.into()).max_concurrent_uni_streams(8u8.into());
        q.transport_config(Arc::new(t));
        Ok(q)
    };
    let any = |p: u16| SocketAddr::from(([0u16; 8], p));
    let udp = quinn::Endpoint::server(quic(&chain)?, any(https)).map_err(|e| format!("UDP port {https}: {e}"))?;
    let (tls_new, tls_now) = watch::channel(Arc::new(config(&chain, b"http/1.1")?));
    if let (Some(c), Some(k)) = (o.get("cert").map(PathBuf::from), o.get("key").map(PathBuf::from)) {
        // a renewed certificate counts for new connections, the running races go on
        let udp = udp.clone();
        tokio::spawn(async move {
            let age = |p: &Path| std::fs::metadata(p).and_then(|m| m.modified()).ok();
            let mut last = age(&c);
            let mut t = tokio::time::interval(Duration::from_secs(60));
            loop {
                t.tick().await;
                let now = age(&c);
                if now == last {
                    continue;
                }
                match pem(&c, &k).and_then(|n| Ok((quic(&n)?, config(&n, b"http/1.1")?))) {
                    Ok((q, h)) => {
                        udp.set_server_config(Some(q));
                        let _ = tls_new.send(Arc::new(h));
                        last = now;
                        println!("new certificate");
                    }
                    Err(e) => eprintln!("new certificate: {e}"), // perhaps only half of it is written, the next minute decides
                }
            }
        });
    }
    let h = hub.clone();
    tokio::spawn(async move {
        while let Some(c) = udp.accept().await {
            let h = h.clone();
            tokio::spawn(async move {
                if let Ok(Ok(c)) = tokio::time::timeout(Duration::from_secs(10), c).await {
                    h.quic(c).await;
                }
            });
        }
    });
    let a = app.clone();
    tokio::spawn(async move {
        let mut t = tokio::time::interval(Duration::from_secs(6 * 3600));
        loop {
            t.tick().await;
            match a.db.tidy().await {
                Ok(l) => a.drop_ghosts(l).await,
                Err(e) => eprintln!("database: {e}"),
            }
        }
    });

    let l80 = TcpListener::bind(any(http)).await.map_err(|e| format!("port {http}: {e}"))?;
    let l443 = TcpListener::bind(any(https)).await.map_err(|e| format!("port {https}: {e}"))?;
    let tls = Tls::new(l443, tls_now);
    println!("DolomitesGP on this computer: http://localhost:{http}");
    for (i, a) in addresses().iter().enumerate() {
        println!("{} http://{a}:{http}", if i == 0 { "on another computer in the same network:" } else { "  if that does not answer:" });
    }
    let one = axum::serve(l80, plain.into_make_service_with_connect_info::<Peer>());
    let two = axum::serve(tls, all.into_make_service_with_connect_info::<Peer>());
    tokio::select! {
        r = async { one.await } => r.map_err(|e| e.to_string()),
        r = async { two.await } => r.map_err(|e| e.to_string()),
        _ = tokio::signal::ctrl_c() => Ok(()),
    }
}
